import { REVISION } from 'three';
import { QUALITY, type QualityName } from '#config';
import { createEngine, type EngineName } from './engines.ts';
import { buildLoad } from './scene.ts';
import { lowFps, percentile } from './stats.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const runButton = $<HTMLButtonElement>('run');
const longButton = $<HTMLButtonElement>('long');
const copyButton = $<HTMLButtonElement>('copy');
const params = new URLSearchParams(location.search);
/** `?quick` acorta las fases para la prueba automática. */
const quick = params.has('quick');
const lines: string[] = [];
let hidden = false;
/** `?engine=WebGPU` fuerza el motor de la prueba larga. */
const forced = params.get('engine');
let bestEngine: EngineName = forced === 'WebGPU' ? 'WebGPU' : 'WebGL';
document.addEventListener('visibilitychange', () => (hidden ||= document.hidden));

const status = (text: string): void => void ($('status').textContent = text);
const pause = (): Promise<void> => new Promise((r) => setTimeout(r, 0));
function print(line: string): void {
  lines.push(line);
  $('out').hidden = false;
  $('out').textContent = lines.join('\n');
}

function gpuName(): string {
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return 'sin WebGL 2';
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return name;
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
  print(`LBS medidor v2 | three r${REVISION} | ${new Date().toISOString().slice(0, 10)}`);
  print(`GPU: ${gpuName()}`);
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
  const totals: Record<EngineName, number> = { WebGL: 0, WebGPU: 0 };
  for (const quality of qualities) {
    for (const name of ['WebGL', 'WebGPU'] as const) {
      const s = samples.get(`${quality} ${name}`);
      if (!s) {
        totals[name] = Number.POSITIVE_INFINITY;
        print(`${quality.padEnd(7)} ${name.padEnd(6)} | no disponible`);
        continue;
      }
      const ms = mean(s.map((x) => x.total));
      totals[name] += ms;
      const spread = (Math.max(...s.map((x) => x.total)) - Math.min(...s.map((x) => x.total))) / ms;
      print(`${quality.padEnd(7)} ${name.padEnd(6)} | ${ms.toFixed(2)} (= ${(1000 / ms).toFixed(0)}) | ${mean(s.map((x) => x.cpu)).toFixed(2)} | ${mean(s.map((x) => x.first)).toFixed(0)} ms | ${(spread * 100).toFixed(0)} % | ${s[0]!.calls} | ${s[0]!.triangles}`);
    }
  }
  if (!forced) bestEngine = totals.WebGPU < totals.WebGL ? 'WebGPU' : 'WebGL';
}

async function endurance(name: EngineName, quality: QualityName, seconds: number): Promise<void> {
  const engine = await createEngine(name, ...resolution(quality));
  if (!engine) return;
  const load = buildLoad(QUALITY[quality]);
  $('view').replaceChildren(engine.canvas);
  const heap = (): number => ((performance as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? Number.NaN) / 1024 ** 2;
  const times: number[] = [];
  let heapStart = Number.NaN;
  let begin = 0;
  let last = 0;
  let pending = 0;
  await new Promise<void>((done, fail) => {
    const step = (t: number): void => {
      begin ||= t;
      // Dos fotogramas en vuelo como máximo; si la GPU no llega, este hueco cuenta como retraso.
      if (pending >= 2) {
        requestAnimationFrame(step);
        return;
      }
      const elapsed = (t - begin) / 1000;
      if (elapsed > Math.min(5, seconds / 4) && last) {
        if (Number.isNaN(heapStart)) heapStart = heap();
        times.push(t - last);
      }
      last = t;
      load.move(elapsed);
      engine.onscreen(load.scene, load.camera);
      pending++;
      engine.presented().then(() => pending--, fail);
      if (Math.floor(elapsed) % 5 === 0) status(`Prueba larga: ${name}, calidad ${quality}. Faltan ${Math.max(0, Math.ceil((seconds - elapsed) / 60))} min…`);
      if (elapsed < seconds) requestAnimationFrame(step);
      else done();
    };
    requestAnimationFrame(step);
  });
  await engine.presented();
  const half = Math.floor(times.length / 2);
  const fps = (v: number[]): string => (1000 / (v.reduce((a, b) => a + b, 0) / v.length)).toFixed(1);
  print('');
  print(`Prueba larga ${seconds} s, ${name}, ${quality}: ${fps(times)} FPS | 1 % peor ${lowFps(times).toFixed(1)} FPS | mitades ${fps(times.slice(0, half))} / ${fps(times.slice(half))} | parones > 100 ms: ${times.filter((t) => t > 100).length} | memoria JS ${heapStart.toFixed(0)} → ${heap().toFixed(0)} MB`);
  load.dispose();
  engine.dispose();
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
    runButton.disabled = longButton.disabled = copyButton.disabled = false;
  }
}

runButton.onclick = () => void guarded(comparison);
longButton.onclick = () => void guarded(async () => {
  const seconds = quick ? 6 : 600;
  try {
    await endurance(bestEngine, 'low', seconds);
  } catch (error) {
    if (bestEngine === 'WebGL') throw error;
    print(`AVISO: WebGPU ha fallado al mostrar en pantalla (${String(error)}). Se repite con WebGL.`);
    await endurance('WebGL', 'low', seconds);
  }
});
copyButton.onclick = async () => {
  try {
    await navigator.clipboard.writeText(lines.join('\n'));
    status('Copiado.');
  } catch {
    getSelection()?.selectAllChildren($('out'));
    status('Pulsa Ctrl+C para copiar el texto seleccionado.');
  }
};
