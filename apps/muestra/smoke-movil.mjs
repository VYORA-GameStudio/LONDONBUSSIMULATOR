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
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.css': 'text/css', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json' };
let sent = 0;
const names = [];
const server = createServer((req, res) => {
  const path = join(dir, new URL(req.url, 'http://x').pathname.replace(/\/$/, '/index.html'));
  if (!path.startsWith(dir) || !existsSync(path)) return res.writeHead(404).end();
  res.writeHead(200, { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream' });
  names.push(path);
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
const seen = (id, yes = true) => page.waitForSelector(id, { state: yes ? 'visible' : 'hidden', timeout: 20_000 }).then(() => true, () => false);
const until = (test, arg, timeout = 30_000) => page.waitForFunction(test, arg, { timeout }).then(() => true, () => false);
const screen = (name, timeout) => until((n) => document.body.dataset.pantalla === n, name, timeout);
const shot = (name) => page.screenshot({ path: join(out, `movil-${model}-${name}.png`), timeout: 60_000 });
/** Botones a la vista: tamaño de dedo, dentro de la pantalla y sin pisarse. */
const buttons = async (where, inside) => {
  const { width, height } = page.viewportSize();
  const boxes = await page.evaluate((s) => [...document.querySelectorAll(`${s} button`)].filter((b) => b.checkVisibility()).map((b) => ({ id: b.id, ...b.getBoundingClientRect().toJSON() })), inside);
  check(boxes.length > 0 && boxes.every((b) => b.width >= 44 && b.height >= 44), `${where}: botones de 44 px o más`);
  check(boxes.every((b) => b.left >= 0 && b.top >= 0 && b.right <= width && b.bottom <= height), `${where}: ningún botón se sale`);
  check(boxes.every((a, i) => boxes.every((b, j) => j <= i || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top)), `${where}: los botones no se pisan`);
};
const flat = page.viewportSize();
const upright = { width: flat.height, height: flat.width };

// ---------------------------------------------------------------- entrada y menú
await page.goto(`${url}#calidad=high&motor=WebGPU`);
check(await screen('menu'), 'tras la entrada sale el menú');
await page.waitForTimeout(800);
check(!/\.glb/.test(names.join()), `el menú no espera a Londres: entra con ${(sent / 1e6).toFixed(1)} MB`);
await buttons('menú', '#menu');
await shot('menu');
await page.tap('[data-hoja=ajustes]');
check(await seen('#hoja'), 'abre los ajustes');
check(!(await page.isVisible('#calidad')), 'sin selector de calidad en el móvil');
await page.waitForTimeout(400);
await shot('ajustes');
await page.tap('#cerrar');
check(await seen('#hoja', false), 'cierra los ajustes');
await page.setViewportSize(upright);
check(await seen('#girar'), 'en vertical pide girar el móvil');
await shot('vertical');
await page.setViewportSize(flat);

// ---------------------------------------------------------------- carga y salida en el Big Ben
await page.tap('#play');
check(await screen('carga'), 'Jugar lleva a la pantalla de carga');
check(await until(() => parseInt(document.querySelector('#tanto').textContent) > 20), 'la barra avanza');
await shot('carga');
check(await screen('juego', 90_000), 'al terminar empieza el juego');
check(sent < 57e6, `empieza con ${(sent / 1e6).toFixed(0)} MB descargados`);
check(await until(() => window.muestra?.device().playing), 'dibuja');
const state = () => page.evaluate(() => window.muestra.device());
let s = await state();
check(s.mobile && s.quality === 'medium' && s.engine === 'WebGL', 'calidad media aunque se pida alta');
check(Math.hypot(s.x - 271.7, s.z - 359.2) < 90 && s.place === 'calle' && s.free, 'empieza de pie junto al Big Ben');
check(await until(() => Boolean(document.fullscreenElement)), 'a pantalla completa');
await page.setViewportSize(flat);
await buttons('a pie', '#hud');
await shot('juego');

// ---------------------------------------------------------------- gestos
const cdp = await context.newCDPSession(page);
const touch = (type, ...points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y, id]) => ({ x, y, id })) });
const { width: w, height: h } = page.viewportSize();
const [px, py] = [w * 0.16, h * 0.68];
await touch('touchStart', [px, py, 1]);
await touch('touchMove', [px, py - 60, 1]);
check(await until((a) => Math.hypot(window.muestra.device().x - a.x, window.muestra.device().z - a.z) > 0.3, s), 'la palanca anda');
const before = await state();
await touch('touchStart', [px, py - 60, 1], [w * 0.55, h * 0.45, 2]);
await touch('touchMove', [px, py - 60, 1], [w * 0.67, h * 0.45, 2]);
check(await until((a) => Math.abs(window.muestra.device().yaw - a.yaw) > 0.2, before), 'otro dedo mira a la vez');
check((await state()).yaw < before.yaw, 'arrastrar a la derecha mira a la derecha');
const run = await page.locator('#run').boundingBox();
await touch('touchStart', [px, py - 60, 1], [w * 0.67, h * 0.45, 2], [run.x + 30, run.y + 30, 3]);
check(await until(() => window.muestra.device().running), 'Correr responde con la palanca pulsada');
await touch('touchEnd');
await page.waitForTimeout(3000);
s = await state();
await page.waitForTimeout(1500);
const after = await state();
check(Math.hypot(after.x - s.x, after.z - s.z) < 0.01, 'al soltar se para');
await touch('touchStart', [w * 0.55, h * 0.4, 1], [w * 0.65, h * 0.4, 2]);
await touch('touchMove', [w * 0.5, h * 0.4, 1], [w * 0.7, h * 0.4, 2]);
await touch('touchEnd');
check((await state()).fov < s.fov - 1, 'dos dedos acercan');

// ---------------------------------------------------------------- a bordo
await page.tap('#ride');
check(await until(() => window.muestra.device().place === 'fuera'), 'Autobús lo sigue desde fuera');
await page.waitForTimeout(2500);
await buttons('a bordo', '#hud');
await shot('fuera');
for (const place of ['conductor', 'abajo', 'arriba']) {
  await page.tap('#cam');
  check(await until((p) => window.muestra.device().place === p, place), `Cámara pasa a «${place}»`);
  await page.waitForTimeout(1500);
  await shot(place);
}
s = await state();
await touch('touchStart', [w * 0.5, h * 0.45, 1]);
await touch('touchMove', [w * 0.62, h * 0.45, 1]);
await touch('touchEnd');
check((await state()).yaw < s.yaw - 0.2, 'a bordo se mira alrededor');
await page.tap('#ride');
check(await until(() => window.muestra.device().place === 'calle'), 'baja del autobús');
await page.waitForTimeout(500);
check((await state()).free, 'aterriza donde se puede andar');
// un dedo cuyo final se pierde no deja la palanca enganchada
await page.evaluate(() => document.querySelector('#zone').dispatchEvent(new PointerEvent('pointerdown', { pointerId: 77, clientX: 90, clientY: 250, bubbles: true })));
await page.touchscreen.tap(w * 0.6, h * 0.4);
check(!(await page.evaluate(() => document.querySelector('#stick').classList.contains('activa'))), 'la palanca no se queda enganchada');

// ---------------------------------------------------------------- pausa
await page.tap('#pausa');
check((await screen('pausa')) && !(await state()).playing, 'la pausa deja de dibujar');
await page.waitForTimeout(500);
await buttons('pausa', '#menu');
await shot('pausa');
await page.tap('#play');
check((await screen('juego')) && (await until(() => window.muestra.device().playing)), 'Continuar vuelve al juego');
await page.tap('#pausa');
await screen('pausa');
await page.tap('#salir');
check(await screen('menu'), 'Salir vuelve al menú');
await page.waitForTimeout(500);
await page.tap('#play');
check(await screen('juego', 60_000), 'y se vuelve a jugar');
await page.waitForTimeout(500);
s = await state();
check(Math.hypot(s.x - 271.7, s.z - 359.2) < 90 && s.place === 'calle', 'otra vez desde el Big Ben');
const black = await page.evaluate(() => window.negros);
check(black.cambios > 0 && black.vistos === 0, `sin fotogramas negros (${black.vistos} en ${black.cambios} cambios de tamaño)`);
await browser.close();
server.close();
if (errors.length) {
  console.error(`\n${errors.join('\n')}`);
  process.exit(1);
}
