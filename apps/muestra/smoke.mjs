/**
 * Abre la muestra compilada y captura vistas. Uso:
 * node apps/muestra/smoke.mjs [--vistas 1,3] [--luz nublado] [--salida carpeta] [--motor WebGPU] [--url http://…] [--ancho 1280] [--tiempo s] [--sin-volumenes]
 * Falla si hay errores de consola, si no se dibuja nada o si una vista supera el presupuesto de su calidad. No mide rendimiento.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { QUALITY } from '#config';
import { VIEWS } from './test/views.ts';

/** La vista 0 es la salida del juego, junto al Big Ben. */
const START = { x: 374, y: null, z: 345.4, to: [300, 30, 349], fov: 62 };

const option = (name, fallback) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : fallback);
const { chromium } = createRequire(import.meta.url)('playwright');
const width = Number(option('ancho', '1280'));
const out = resolve(option('salida', 'data/build/capturas'));
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-unsafe-webgpu', '--enable-features=Vulkan', '--use-webgpu-adapter=swiftshader'] });
const page = await browser.newPage({ viewport: { width, height: Math.round((width * 9) / 16) } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
const light = option('luz', 'nublado');
const budget = QUALITY[option('calidad', 'medium')];
await page.goto(`${option('url', pathToFileURL(resolve('apps/muestra/dist/index.html')))}#quieto=1&motor=${option('motor', 'WebGL')}&calidad=${option('calidad', 'medium')}&luz=${light}`);
await page.waitForFunction(() => window.muestra?.ready || document.body.dataset.fallo, null, { timeout: 90_000 });
if (!(await page.evaluate(() => window.muestra?.ready))) throw new Error(await page.evaluate(() => document.body.dataset.fallo));
if (process.argv.includes('--sin-volumenes')) await page.evaluate(() => window.muestra.volumes(false));
for (const view of option('vistas', '1').split(',').map(Number)) {
  const engine = await page.evaluate(() => window.muestra.device().engine);
  let counts = await page.evaluate(([v, l, t, draw]) => window.muestra.set(v, l, t, draw), [VIEWS[view - 1] ?? START, light, Number(option('tiempo', '0')), engine !== 'WebGPU']);
  const path = join(out, `${engine === 'WebGPU' ? 'webgpu-' : ''}${light}-${view}.png`);
  if (engine === 'WebGPU') {
    // Chromium sin GPU no presenta WebGPU en pantalla: se leen los píxeles de un destino propio
    const { image, spread, drawn } = await page.evaluate(async ([w, h]) => {
      const { data: raw, ...drawn } = await window.muestra.pixels(w, h);
      const canvas = Object.assign(document.createElement('canvas'), { width: w, height: h });
      canvas.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(raw.buffer, raw.byteOffset, w * h * 4), w, h), 0, 0);
      let low = 255, high = 0;
      for (let i = 0; i < w * h * 4; i += 4) (low = Math.min(low, raw[i])), (high = Math.max(high, raw[i]));
      return { image: canvas.toDataURL('image/png').split(',')[1], spread: high - low, drawn };
    }, [960, 540]);
    counts = drawn;
    writeFileSync(path, Buffer.from(image, 'base64'));
    if (spread < 60) errors.push(`vista ${view}: imagen uniforme en WebGPU`);
  } else await page.screenshot({ path, timeout: 90_000 });
  console.log(`${engine} vista ${view} ${light}: ${counts.calls} llamadas, ${(counts.triangles / 1e6).toFixed(2)} M triángulos`);
  if (counts.triangles < 5e4) errors.push(`vista ${view}: casi vacía`);
  if (engine !== 'WebGPU' && (counts.triangles > budget.triangles || counts.calls > budget.drawCalls)) errors.push(`vista ${view}: por encima del presupuesto`); // WebGPU cuenta cada pieza de un lote como una llamada
}
if (option('motor', 'WebGL') === 'WebGL') {
  // las cámaras de a bordo, con el interior detallado
  for (const place of ['fuera', 'conductor', 'abajo', 'arriba']) {
    const counts = await page.evaluate((p) => window.muestra.board(p), place);
    await page.screenshot({ path: join(out, `bordo-${place}.png`), timeout: 90_000 });
    console.log(`a bordo, ${place}: ${counts.calls} llamadas, ${(counts.triangles / 1e6).toFixed(2)} M triángulos`);
    if (counts.triangles > budget.triangles || counts.calls > budget.drawCalls) errors.push(`a bordo, ${place}: por encima del presupuesto`);
  }
  // las ruedas apoyan en el asfalto dibujado: en la salida, en el puente y a lo largo de Whitehall
  let [worst, bridge] = [0, 0];
  for (const spot of [[360, 340.3, Math.PI / 2], [159, 250, 0], [150, 60, 0], [126.3, -81.2, 0.19]]) {
    const gaps = await page.evaluate(async (s) => (await window.muestra.place(...s), window.muestra.wheelGaps()), spot);
    if (gaps.some(Number.isNaN)) errors.push(`${spot}: una rueda está fuera del asfalto`);
    worst = Math.max(worst, ...gaps.map(Math.abs));
  }
  bridge = Math.max(...(await page.evaluate(async () => (await window.muestra.place(420, 335, -Math.PI / 2), window.muestra.wheelGaps()))).map(Math.abs));
  console.log(`separación máxima entre rueda y asfalto: ${(worst * 1000).toFixed(0)} mm; en el tablero del puente, ${(bridge * 1000).toFixed(0)} mm`);
  // se conduce de verdad: acelera, gira a la izquierda y frena hasta pararse
  const run = await page.evaluate(async () => {
    const { muestra: m } = window;
    const state = () => ({ ...m.device().bus });
    await m.place(159, 250, 0);
    await m.serve('24', 'outbound');
    await m.drive(2, { brake: 1 }); // lo que tardan en cerrarse las puertas
    const a = state();
    await m.drive(5, { throttle: 0.7 });
    const b = state();
    await m.drive(1.5, { throttle: 0.2, wheel: 0.3 });
    const c = state();
    await m.drive(5, { brake: 0.6 });
    return { a, b, c, d: state(), short: m.device().short };
  });
  console.log(`conducción: ${(run.b.speed * 3.6).toFixed(0)} km/h a los 5 s; los brazos llegan al volante (faltan ${(run.short * 1000).toFixed(0)} mm)`);
  if (!(run.b.speed > 2 && run.b.z < run.a.z - 5)) errors.push('al acelerar no avanza');
  if (!(run.c.heading > run.b.heading + 0.02)) errors.push('al girar el volante a la izquierda no gira');
  if (Math.abs(run.d.speed) > 0.05) errors.push('al frenar no se para');
  if (run.short > 0.08) errors.push('las manos no llegan al volante');
  if (!(worst < 0.03 && bridge < 0.06)) errors.push('las ruedas no apoyan en el asfalto');
}
await browser.close();
if (errors.length) {
  console.error(errors.join('\n'));
  process.exit(1);
}
