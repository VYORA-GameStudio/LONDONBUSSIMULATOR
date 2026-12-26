/**
 * Prueba la muestra como un móvil emulado, con toques reales. Uso, tras `npm run demo:web`:
 * node apps/muestra/smoke-movil.mjs [--movil "Pixel 7"] [--salida carpeta]
 * No mide rendimiento ni sustituye a un teléfono de verdad.
 */
import { createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { extname, join, resolve } from 'node:path';

const option = (name, fallback) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : fallback);
const { chromium, devices } = createRequire(import.meta.url)('playwright');
const out = resolve(option('salida', 'data/build/capturas'));
const model = option('movil', 'Pixel 7');
mkdirSync(out, { recursive: true });
const dir = resolve(option('dir', 'apps/muestra/dist-web'));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
let sent = 0;
const server = createServer((req, res) => {
  const path = join(dir, new URL(req.url, 'http://x').pathname.replace(/\/$/, '/index.html'));
  if (!path.startsWith(dir) || !existsSync(path)) return res.writeHead(404).end();
  res.writeHead(200, { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream' });
  sent += statSync(path).size;
  createReadStream(path).pipe(res);
}).listen(0);
const url = `http://localhost:${server.address().port}/`;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const errors = [];
const check = (ok, what) => (console.log(`${ok ? '✓' : '✘'} ${what}`), ok || errors.push(what));
const { defaultBrowserType: _, ...device } = devices[`${model} landscape`];
// a un tercio de la resolución: aquí dibuja la CPU
const context = await browser.newContext({ ...device, deviceScaleFactor: 1 });
const page = await context.newPage();
// cambiar el tamaño del lienzo lo borra: si nada dibuja después en el mismo fotograma, se ve negro
await page.addInitScript(() => {
  let blank = false;
  window.negros = { cambios: 0, vistos: 0 };
  const width = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, 'width');
  Object.defineProperty(HTMLCanvasElement.prototype, 'width', { ...width, set(v) { width.set.call(this, v); if (this.isConnected) (blank = true), window.negros.cambios++; } });
  const gl = WebGL2RenderingContext.prototype;
  for (const name of ['drawElements', 'drawArrays']) { const draw = gl[name]; gl[name] = function (...a) { blank = false; return draw.apply(this, a); }; }
  const raf = window.requestAnimationFrame;
  window.requestAnimationFrame = (f) => raf((t) => { f(t); if (blank && window.muestra?.device().playing) window.negros.vistos++, (blank = false); });
});
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => m.type() === 'error' && !/404/.test(m.text()) && errors.push(m.text()));
page.on('response', (r) => r.status() >= 400 && !/favicon/.test(r.url()) && errors.push(`${r.status()} ${r.url()}`));
await page.goto(`${url}#calidad=high&motor=WebGPU&vista=1`);
await page.waitForFunction(() => window.muestra?.ready, null, { timeout: 90_000 });
const entry = sent;
check(entry < 55e6, `entra con ${(entry / 1e6).toFixed(0)} MB descargados`);
const state = () => page.evaluate(() => window.muestra.device());
const flat = page.viewportSize();
const upright = { width: flat.height, height: flat.width };
let s = await state();
check(s.mobile && s.quality === 'medium' && (await page.inputValue('#engine')) === 'WebGL', 'calidad media aunque se pida alta');
check(!(await page.isVisible('#quality')), 'sin selector de calidad');
check(!s.playing && (await page.isVisible('#play')), 'espera al botón de jugar');
await page.setViewportSize(upright);
const seen = (id, yes = true) => page.waitForSelector(id, { state: yes ? 'visible' : 'hidden', timeout: 20_000 }).then(() => true, () => false);
check(await seen('#turn'), 'en vertical pide girar el móvil');
await page.screenshot({ path: join(out, `movil-${model}-vertical.png`), timeout: 60_000 });
await page.setViewportSize(flat);
await page.tap('#play');
await page.waitForFunction(() => window.muestra.device().playing, null, { timeout: 20_000 });
check(await seen('#gate', false), 'en horizontal se juega');
check(await page.waitForFunction(() => Boolean(document.fullscreenElement), null, { timeout: 20_000 }).then(() => true, () => false), 'a pantalla completa');
await page.setViewportSize(flat);

const cdp = await context.newCDPSession(page);
const touch = (type, ...points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y, id]) => ({ x, y, id })) });
const until = (test, arg) => page.waitForFunction(test, arg, { timeout: 30_000 }).then(() => true, () => false);
const { width: w, height: h } = page.viewportSize();
s = await state();
const [px, py] = [w * 0.16, h * 0.68];
await touch('touchStart', [px, py, 1]);
await touch('touchMove', [px, py - 60, 1]);
check(await until((a) => Math.hypot(window.muestra.device().x - a.x, window.muestra.device().z - a.z) > 0.3, s), 'la palanca anda');
const before = await state();
await touch('touchStart', [px, py - 60, 1], [w * 0.62, h * 0.45, 2]);
await touch('touchMove', [px, py - 60, 1], [w * 0.74, h * 0.45, 2]);
check(await until((a) => Math.abs(window.muestra.device().yaw - a.yaw) > 0.2, before), 'otro dedo mira a la vez');
check((await state()).yaw < before.yaw, 'arrastrar a la derecha mira a la derecha');
const run = await page.locator('#run').boundingBox();
await touch('touchStart', [px, py - 60, 1], [w * 0.74, h * 0.45, 2], [run.x + 30, run.y + 30, 3]);
check(await until(() => window.muestra.device().running), 'Correr responde con la palanca pulsada');
await page.screenshot({ path: join(out, `movil-${model}-juego.png`), timeout: 60_000 });
await touch('touchEnd');
await page.waitForTimeout(3000);
s = await state();
await page.waitForTimeout(1500);
let after = await state();
check(Math.hypot(after.x - s.x, after.z - s.z) < 0.01, 'al soltar se para');
await touch('touchStart', [w * 0.55, h * 0.4, 1], [w * 0.65, h * 0.4, 2]);
await touch('touchMove', [w * 0.5, h * 0.4, 1], [w * 0.7, h * 0.4, 2]);
await touch('touchEnd');
check((await state()).fov < s.fov - 1, 'dos dedos acercan');
await page.tap('#next');
check(await until((a) => Math.hypot(window.muestra.device().x - a.x, window.muestra.device().z - a.z) > 3, after), 'cambia de vista');
check(await page.waitForFunction(() => window.muestra.device().pending === 0, null, { timeout: 90_000 }).then(() => true, () => false), 'llega el detalle de la vista nueva');
await page.tap('#fly');
check(await page.locator('#up').isVisible().catch(() => false) || (await until(() => document.body.classList.contains('volando'))), 'vuela y salen subir y bajar');
s = await state();
const up = await page.locator('#up').boundingBox();
await touch('touchStart', [up.x + 20, up.y + 20, 1]);
check(await until((a) => window.muestra.device().y > a.y + 0.5, s), 'mantener «Subir» sube');
await touch('touchEnd');
const boxes = await page.evaluate(() => [...document.querySelectorAll('#hud button')].filter((b) => b.offsetParent !== null || getComputedStyle(b).display !== 'none').map((b) => ({ id: b.id, ...b.getBoundingClientRect().toJSON() })));
check(boxes.every((b) => b.width >= 44 && b.height >= 44), 'botones de 44 px o más');
check(boxes.every((b) => b.left >= 0 && b.top >= 0 && b.right <= w && b.bottom <= h), 'ningún botón se sale');
check(boxes.every((a, i) => boxes.every((b, j) => j <= i || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top)), 'los botones no se pisan');
await page.tap('#ride');
check(await until(() => window.muestra.device().follow), 'sigue al autobús');
await touch('touchStart', [px, py, 1]);
await touch('touchMove', [px, py - 60, 1]);
check(await until(() => !window.muestra.device().follow && !window.muestra.device().flying), 'la palanca deja de seguirlo y baja a pie');
check((await state()).free, 'aterriza donde se puede andar');
await touch('touchEnd');
// un dedo cuyo final se pierde no deja la palanca enganchada
await page.evaluate(() => document.querySelector('#zone').dispatchEvent(new PointerEvent('pointerdown', { pointerId: 77, clientX: 90, clientY: 250, bubbles: true })));
await page.touchscreen.tap(w * 0.6, h * 0.4);
check(!(await page.evaluate(() => document.querySelector('#stick').classList.contains('activa'))), 'la palanca no se queda enganchada');
await page.tap('#ride');
check(await until(() => window.muestra.device().follow), 'vuelve a seguirlo');
await page.screenshot({ path: join(out, `movil-${model}-autobus.png`), timeout: 60_000 });
await page.tap('#menu');
check((await page.isVisible('#top')) && (await page.isVisible('#info')), 'abre el menú');
await page.screenshot({ path: join(out, `movil-${model}-menu.png`), timeout: 60_000 });
await page.tap('#menu');
const black = await page.evaluate(() => window.negros);
check(black.cambios > 0 && black.vistos === 0, `sin fotogramas negros (${black.vistos} en ${black.cambios} cambios de tamaño)`);
await browser.close();
server.close();
if (errors.length) {
  console.error(`\n${errors.join('\n')}`);
  process.exit(1);
}
