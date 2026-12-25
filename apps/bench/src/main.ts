import { REVISION } from 'three';
import { QUALITY, type QualityName } from '#config';
import { createEngine, type EngineName } from './engines.ts';
import { buildLoad } from './scene.ts';
import { lowFps, percentile } from './stats.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const runButton = $<HTMLButtonElement>('run');
const longButton = $<HTMLButtonElement>('long');
const copyButton = $<HTMLButtonElement>('copy');
/** `?quick` acorta las fases para la prueba automática. */
const quick = new URLSearchParams(location.search).has('quick');
const lines: string[] = [];
let hidden = false;
document.addEventListener('visibilitychange', () => (hidden ||= document.hidden));

const status = (text: string): void => void ($('status').textContent = text);
const pause = (): Promise<void> => new Promise((r) => setTimeout(r, 0));
function print(line: string): void {
  lines.push(line);
  $('out').hidden = false;
  $('out').textContent = lines.join('\n');
}

async function refreshRate(): Promise<number> {
  const times: number[] = [];
  await new Promise<void>((done) => {
    const step = (t: number): void => {
      times.push(t);
      if (times.length < 40) requestAnimationFrame(step);
      else done();
    };
    requestAnimationFrame(step);
  });
  return 1000 / percentile(times.slice(1).map((t, i) => t - times[i]!), 0.5);
}

async function header(): Promise<void> {
  const memory = (navigator as { deviceMemory?: number }).deviceMemory;
  print(`LBS medidor v3 | three r${REVISION} | ${new Date().toISOString().slice(0, 10)}`);
  for (const name of ['WebGL', 'WebGPU'] as const) {
    const engine = await createEngine(name, 16, 16);
    print(`GPU ${name}: ${engine?.gpu ?? 'no disponible'}`);
    engine?.dispose();
  }
  print(`Hilos CPU: ${navigator.hardwareConcurrency} | RAM según navegador: ${memory ? `${memory} GB (puede quedarse corto)` : 'no disponible'}`);
  print(`Pantalla: ${screen.width}x${screen.height} x${devicePixelRatio} | ${(await refreshRate()).toFixed(0)} Hz`);
  print(`Navegador: ${navigator.userAgent}`);
}

const resolution = (q: QualityName): [number, number] => (quick ? [160, 90] : [1920 * QUALITY[q].renderScale, 1080 * QUALITY[q].renderScale]);

/** Coste por imagen sin límite del monitor, en ms: [total, CPU]. */
async function measure(name: EngineName, quality: QualityName): Promise<{ total: number; cpu: number; first: number; calls: number; triangles: number } | null> {
  const engine = await createEngine(name, ...resolution(quality));
  if (!engine) return null;
  const load = buildLoad(QUALITY[quality]);
  $('view').replaceChildren(engine.canvas);
  try {
    const t0 = performance.now();
    engine.offscreen(load.scene, load.camera);
    // Antes de esperar: WebGPURenderer pone los contadores a cero en el siguiente ciclo.
    const { calls, triangles } = engine.counts();
    await engine.finish();
    const first = performance.now() - t0;
    const batch = 4;
    const total: number[] = [];
    const cpu: number[] = [];
    const warm = performance.now() + (quick ? 0 : 1000);
    const end = warm + (quick ? 200 : 4000);
    let frame = 0;
    do {
      const start = performance.now();
      let submit = 0;
      for (let i = 0; i < batch; i++) {
        load.move(frame++ / 60);
        const s = performance.now();
        engine.offscreen(load.scene, load.camera);
        submit += performance.now() - s;
      }
      await engine.finish();
      if (start >= warm) {
        total.push((performance.now() - start) / batch);
        cpu.push(submit / batch);
      }
      if (frame % 32 === 0) await pause();
    } while (performance.now() < end || !total.length);
    return { total: percentile(total, 0.5), cpu: percentile(cpu, 0.5), first, calls, triangles };
  } finally {
    load.dispose();
    engine.dispose();
  }
}

/** Solo hay diferencia si supera el 10 % y también lo que varía cada motor entre rondas. */
function compare(found: readonly { name: EngineName; ms: number; spread: number }[]): string {
  const [a, b] = [...found].sort((x, y) => x.ms - y.ms);
  if (!a || !b) return 'sin comparación';
  const gap = b.ms / a.ms - 1;
  return gap > Math.max(0.1, a.spread, b.spread) ? `${a.name} ${(gap * 100).toFixed(0)} % más rápido` : 'empate';
}

async function comparison(): Promise<void> {
  const qualities = Object.keys(QUALITY) as QualityName[];
  const samples = new Map<string, NonNullable<Awaited<ReturnType<typeof measure>>>[]>();
  // Segunda ronda en orden inverso: compensa el calentamiento y las cachés.
  const rounds: EngineName[][] = quick ? [['WebGL', 'WebGPU']] : [['WebGL', 'WebGPU'], ['WebGPU', 'WebGL']];
  let done = 0;
  for (const order of rounds) {
    for (const quality of qualities) {
      for (const name of order) {
        status(`Midiendo ${name}, calidad ${quality} (${++done} de ${rounds.length * qualities.length * 2})…`);
        await pause();
        const result = await measure(name, quality);
        if (result) samples.set(`${quality} ${name}`, [...(samples.get(`${quality} ${name}`) ?? []), result]);
      }
    }
  }
  print('');
  print('calidad motor  | ms/imagen (= FPS máx.) | ms CPU | 1.ª imagen | dispersión | llamadas | triángulos');
  const mean = (v: number[]): number => v.reduce((a, b) => a + b, 0) / v.length;
  const verdicts: string[] = [];
  for (const quality of qualities) {
    const found: { name: EngineName; ms: number; spread: number }[] = [];
    for (const name of ['WebGL', 'WebGPU'] as const) {
      const s = samples.get(`${quality} ${name}`);
      if (!s) {
        print(`${quality.padEnd(7)} ${name.padEnd(6)} | no disponible`);
        continue;
      }
      const ms = mean(s.map((x) => x.total));
      const spread = (Math.max(...s.map((x) => x.total)) - Math.min(...s.map((x) => x.total))) / ms;
      found.push({ name, ms, spread });
      print(`${quality.padEnd(7)} ${name.padEnd(6)} | ${ms.toFixed(2)} (= ${(1000 / ms).toFixed(0)}) | ${mean(s.map((x) => x.cpu)).toFixed(2)} | ${mean(s.map((x) => x.first)).toFixed(0)} ms | ${(spread * 100).toFixed(0)} % | ${s[0]!.calls} | ${s[0]!.triangles}`);
    }
    verdicts.push(`${quality} ${compare(found)}`);
  }
  print(`Diferencia: ${verdicts.join(' | ')}`);
}

interface Endurance {
  readonly times: number[];
  readonly heap: number;
}

async function endurance(name: EngineName, quality: QualityName, seconds: number, label: string): Promise<Endurance | null> {
  const engine = await createEngine(name, ...resolution(quality));
  if (!engine) return null;
  const load = buildLoad(QUALITY[quality]);
  $('view').replaceChildren(engine.canvas);
  const times: number[] = [];
  let begin = 0;
  let last = 0;
  let pending = 0;
  try {
    await new Promise<void>((done, fail) => {
      const step = (t: number): void => {
        begin ||= t;
        // Dos fotogramas en vuelo como máximo; si la GPU no llega, este hueco cuenta como retraso.
        if (pending >= 2) {
          requestAnimationFrame(step);
          return;
        }
        const elapsed = (t - begin) / 1000;
        if (elapsed > Math.min(5, seconds / 4) && last) times.push(t - last);
        last = t;
        load.move(elapsed);
        try {
          engine.onscreen(load.scene, load.camera);
        } catch (error) {
          fail(error);
          return;
        }
        pending++;
        engine.presented().then(() => pending--, fail);
        if (Math.floor(elapsed) % 5 === 0) status(`${label}: ${name}, calidad ${quality}. Quedan ${Math.max(0, Math.ceil((seconds - elapsed) / 60))} min de este bloque…`);
        if (elapsed < seconds) requestAnimationFrame(step);
        else done();
      };
      requestAnimationFrame(step);
    });
    await engine.presented();
    return { times, heap: ((performance as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? 0) / 1024 ** 2 };
  } finally {
    load.dispose();
    engine.dispose();
  }
}

/** Diez minutos por motor en orden WebGL, WebGPU, WebGPU, WebGL: el calor acumulado afecta a ambos por igual. */
async function longTest(): Promise<void> {
  const seconds = quick ? 4 : 300;
  const order: EngineName[] = ['WebGL', 'WebGPU', 'WebGPU', 'WebGL'];
  const blocks: Record<EngineName, Endurance[]> = { WebGL: [], WebGPU: [] };
  const failed = new Set<EngineName>();
  print('');
  for (const [i, name] of order.entries()) {
    if (failed.has(name)) continue;
    try {
      const result = await endurance(name, 'low', seconds, `Bloque ${i + 1} de 4`);
      if (result) blocks[name].push(result);
      else failed.add(name);
    } catch (error) {
      failed.add(name);
      print(`AVISO: ${name} ha fallado al mostrar en pantalla (${String(error)}).`);
    }
  }
  const fps = (v: number[]): string => (1000 / (v.reduce((a, b) => a + b, 0) / v.length)).toFixed(1);
  for (const name of ['WebGL', 'WebGPU'] as const) {
    const done = blocks[name];
    const times = done.flatMap((b) => b.times);
    if (!times.length) {
      print(`Prueba larga ${name}: sin resultado`);
      continue;
    }
    print(`Prueba larga ${name}, low, ${done.length} × ${seconds} s: ${fps(times)} FPS | 1 % peor ${lowFps(times).toFixed(1)} FPS | bloques ${done.map((b) => fps(b.times)).join(' / ')} | parones > 100 ms: ${times.filter((t) => t > 100).length} | memoria JS ${done.map((b) => b.heap.toFixed(0)).join(' / ')} MB`);
  }
}

async function guarded(task: () => Promise<void>): Promise<void> {
  runButton.disabled = longButton.disabled = copyButton.disabled = true;
  hidden = document.hidden;
  document.body.dataset['state'] = 'running';
  try {
    if (!lines.length) await header();
    await task();
    if (hidden) print('AVISO: la ventana se ocultó durante la medición; repítela.');
    status('Terminado. Pulsa «Copiar resultado» y pégalo en el chat.');
    document.body.dataset['state'] = 'done';
  } catch (error) {
    print(`ERROR: ${String(error)}`);
    status('Algo ha fallado. Copia el resultado igualmente: el error ayuda.');
    document.body.dataset['state'] = 'error';
  } finally {
    $('view').replaceChildren();
    runButton.disabled = longButton.disabled = copyButton.disabled = false;
  }
}

runButton.onclick = () => void guarded(comparison);
longButton.onclick = () => void guarded(longTest);
copyButton.onclick = async () => {
  try {
    await navigator.clipboard.writeText(lines.join('\n'));
    status('Copiado.');
  } catch {
    getSelection()?.selectAllChildren($('out'));
    status('Pulsa Ctrl+C para copiar el texto seleccionado.');
  }
};
