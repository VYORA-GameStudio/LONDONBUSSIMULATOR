// Abre el HTML generado como lo hará el usuario (file://) y comprueba que mide sin errores.
// Los tiempos no valen: este navegador puede estar dibujando por CPU.
import { createRequire } from 'node:module';

// require: así encuentra también un Playwright instalado de forma global.
const { chromium } = createRequire(import.meta.url)('playwright');

const browser = await chromium.launch({ args: ['--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader', '--enable-features=Vulkan'] });
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
await page.goto(new URL('./dist/index.html?quick', import.meta.url).href);
const finished = () => page.waitForFunction(() => ['done', 'error'].includes(document.body.dataset.state), null, { timeout: 90_000 });
for (const id of ['run', 'long']) {
  await page.click(`#${id}`);
  await finished();
}
const text = await page.textContent('#out');
// Chromium sin GPU no puede mostrar WebGPU en pantalla (tampoco sin Three.js): se admite si el medidor avisa.
if (text.includes('AVISO: WebGPU')) errors.length = 0;
if (process.argv[2]) await page.screenshot({ path: process.argv[2], fullPage: true });
await browser.close();
console.log(text);
const calls = [...text.matchAll(/^(low|medium|high)\s+Web(?:GL|GPU) .*\| (\d+) \| (\d+)$/gm)];
if (errors.length || text.includes('ERROR') || calls.length !== 6 || calls.some((c) => c[1] === '0') || !/^Prueba larga WebGL, low, 2 × /m.test(text) || !/^Prueba larga WebGPU/m.test(text) || /NaN|Infinity/.test(text)) {
  console.error('FALLO', errors);
  process.exit(1);
}
