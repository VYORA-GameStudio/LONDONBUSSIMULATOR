/**
 * Abre la muestra compilada y captura vistas. Uso:
 * node apps/muestra/smoke.mjs [--vistas 1,3] [--luz sol] [--salida carpeta] [--ancho 1280] [--tiempo s] [--sin-volumenes]
 * Falla si hay errores de consola o si no se dibuja nada. No mide rendimiento.
 */
import { mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const option = (name, fallback) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : fallback);
const { chromium } = createRequire(import.meta.url)('playwright');
const width = Number(option('ancho', '1280'));
const out = resolve(option('salida', 'data/build/capturas'));
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width, height: Math.round((width * 9) / 16) } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
const light = option('luz', 'sol');
await page.goto(`${pathToFileURL(resolve('apps/muestra/dist/index.html'))}#quieto=1&calidad=${option('calidad', 'medium')}&luz=${light}`);
await page.waitForFunction(() => window.muestra?.ready || !document.getElementById('load').textContent.startsWith('Cargando'), null, { timeout: 90_000 });
if (!(await page.evaluate(() => window.muestra?.ready))) throw new Error(await page.textContent('#load'));
if (process.argv.includes('--sin-volumenes')) await page.click('#volumes');
await page.evaluate(() => document.body.classList.add('clean'));
for (const view of option('vistas', '1').split(',').map(Number)) {
  const counts = await page.evaluate(([v, l, t]) => window.muestra.set(v - 1, l, t), [view, light, Number(option('tiempo', '0'))]);
  // copia el lienzo justo tras dibujar: sin bucle continuo, el navegador lo vaciaría
  await page.screenshot({ path: join(out, `${light}-${view}.png`), timeout: 90_000 });
  console.log(`vista ${view} ${light}: ${counts.calls} llamadas, ${(counts.triangles / 1e6).toFixed(2)} M triángulos`);
  if (counts.triangles < 1e5) errors.push(`vista ${view}: casi vacía`);
}
await browser.close();
if (errors.length) {
  console.error(errors.join('\n'));
  process.exit(1);
}
