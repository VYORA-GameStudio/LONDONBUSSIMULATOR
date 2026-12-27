/**
 * Abre la muestra compilada y captura vistas. Uso:
 * node apps/muestra/smoke.mjs [--vistas 1,3] [--luz sol] [--salida carpeta] [--motor WebGPU] [--url http://…] [--ancho 1280] [--tiempo s] [--sin-volumenes]
 * Falla si hay errores de consola, si no se dibuja nada o si una vista supera el presupuesto de su calidad. No mide rendimiento.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { QUALITY } from '#config';
import { VIEWS } from './test/views.ts';

/** La vista 0 es la salida del juego, junto al Big Ben. */
const START = { x: 326, y: null, z: 321, to: [271.7, 28, 359.2], fov: 62 };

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
const light = option('luz', 'sol');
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
  // las ruedas apoyan en el asfalto dibujado, en marcha y en la parada
  let worst = 0;
  for (const time of [2, 14, 26, 40]) {
    const gaps = await page.evaluate(async ([l, t, v]) => (await window.muestra.set(v, l, t, false), window.muestra.wheelGaps().flat()), [light, time, VIEWS[0]]);
    if (gaps.some(Number.isNaN)) errors.push(`t=${time}: una rueda está fuera del asfalto`);
    worst = Math.max(worst, ...gaps.map(Math.abs));
  }
  console.log(`separación máxima entre rueda y asfalto: ${(worst * 1000).toFixed(0)} mm`);
  if (!(worst < 0.03)) errors.push('las ruedas no apoyan en el asfalto');
}
await browser.close();
if (errors.length) {
  console.error(errors.join('\n'));
  process.exit(1);
}
