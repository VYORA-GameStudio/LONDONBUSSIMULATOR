import { isMobile } from '#config';
import type { Game, GameUi, Place } from './game.ts';
import nightUrl from './img/menu.webp';
import dayUrl from './img/viaje.webp';
import { fill, filled, canFill, standalone } from './screen.ts';
import { type Settings, loadSettings, saveSettings } from './settings.ts';

/** Pantallas: primera carga, menú, carga del viaje, juego y pausa. El juego (`game.ts`) llega aparte, y Londres, al pulsar Jugar. */
type Screen = 'inicio' | 'menu' | 'carga' | 'juego' | 'pausa';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const body = document.body;
const params = new URLSearchParams(location.hash.slice(1));
const mobile = isMobile({ coarse: matchMedia('(pointer: coarse)').matches, hover: matchMedia('(hover: hover)').matches, forced: params.get('movil') });
const ios = /iP(hone|od|ad)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
/** Las pruebas automáticas entran sin menú y sin que nada se mueva solo. */
const still = params.has('quieto');

const FACTS = [
  'Big Ben es la campana. La torre se llama Elizabeth Tower desde 2012.',
  'La torre del Big Ben mide 96 metros.',
  'Este autobús tiene tres puertas y dos escaleras, y mide 11,2 metros.',
  'La línea 24 cruza Westminster camino de Hampstead Heath.',
  'La planta de los edificios sale de mapas reales, y su altura, de medidas con láser desde el aire.',
  'En Londres se circula por la izquierda: mira a la derecha antes de cruzar.',
];

let settings: Settings = loadSettings(mobile);
if (params.has('calidad') && !mobile) settings = { ...settings, quality: params.get('calidad') as Settings['quality'] };
let game: Game | null = null;
let screen: Screen = 'inicio';
let install: { prompt(): Promise<unknown> } | null = null;

function show(next: Screen): void {
  screen = next;
  body.dataset['pantalla'] = next;
  $('play').querySelector('span')!.textContent = next === 'pausa' ? 'Continuar' : 'Jugar';
  $('salir').hidden = next !== 'pausa';
  $('abrir-instalar').hidden = next !== 'menu' || !mobile || standalone() || !(ios || install);
  if (next === 'juego') game?.resume();
  else game?.pause();
}

function fail(reason: string): void {
  body.dataset['fallo'] = reason;
  $('motivo').textContent = reason;
  $('fallo').hidden = false;
  game?.pause();
}

// ------------------------------------------------------------------ hojas

const TITLES: Readonly<Record<string, string>> = { ajustes: 'Ajustes', controles: 'Controles', instalar: 'Añadir a pantalla de inicio', creditos: 'Créditos' };
let opener: HTMLElement | null = null;

function openSheet(name: string, from: HTMLElement): void {
  opener = from;
  $('hoja-titulo').textContent = TITLES[name]!;
  document.querySelectorAll<HTMLElement>('[data-parte]').forEach((part) => (part.hidden = part.dataset['parte'] !== name));
  $<HTMLInputElement>('completa').checked = filled();
  $('hoja').hidden = false;
  $('cerrar').focus({ preventScroll: true });
}

function closeSheet(): void {
  if ($('hoja').hidden) return;
  $('hoja').hidden = true;
  opener?.focus({ preventScroll: true });
}

function change(next: Partial<Settings>): void {
  const again = game && next.quality && next.quality !== settings.quality;
  settings = { ...settings, ...next };
  saveSettings(settings);
  paint();
  if (again) location.reload(); // la calidad se decide al montar la ciudad
  game?.apply(settings);
}

function paint(): void {
  document.querySelectorAll<HTMLElement>('#calidad button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset['valor'] === settings.quality)));
  $('nota-calidad').textContent = game ? 'Al cambiarla, el juego se vuelve a cargar.' : 'Alta necesita una tarjeta gráfica potente.';
  $<HTMLInputElement>('mirada').value = String(settings.look);
  $<HTMLInputElement>('ver-fps').checked = settings.stats;
  $('stats').hidden = !settings.stats;
}

// ------------------------------------------------------------------ viaje

/** La barra solo avanza: si aparece trabajo nuevo, espera en vez de retroceder. */
let reached = 0;
function progress(part: number, phase: string): void {
  reached = Math.max(reached, Math.min(1, part));
  $('avance').style.transform = `scaleX(${reached})`;
  $('coche').style.transform = `translateX(${reached * 100}%)`;
  $('tanto').textContent = `${Math.round(reached * 100)} %`;
  if ($('fase').textContent !== phase) $('fase').textContent = phase;
  document.querySelectorAll('.linea li').forEach((stop, i) => stop.classList.toggle('hecho', reached >= [0, 0.36, 0.66, 1][i]!));
}

function facts(): () => void {
  let i = Math.floor(Math.random() * FACTS.length);
  const tell = (): void => {
    $('dato').textContent = FACTS[i++ % FACTS.length]!;
    $('dato').classList.remove('cambia');
  };
  tell();
  const timer = setInterval(() => ($('dato').classList.add('cambia'), setTimeout(tell, 420)), 5200);
  return () => clearInterval(timer);
}

let toast: ReturnType<typeof setTimeout> | undefined;
function say(text: string, seconds = 5): void {
  $('aviso').textContent = text;
  $('aviso').classList.add('visible');
  clearTimeout(toast);
  toast = setTimeout(() => $('aviso').classList.remove('visible'), seconds * 1000);
}

const PLACES: Readonly<Record<Place, string>> = { calle: '', fuera: 'Fuera', conductor: 'Conductor', abajo: 'Abajo', arriba: 'Arriba' };

const ui: GameUi = {
  progress,
  fail,
  place: (place) => {
    const aboard = place !== 'calle';
    body.classList.toggle('abordo', aboard);
    $('ride').setAttribute('aria-pressed', String(aboard));
    $('ride').querySelector('span')!.textContent = aboard ? 'Bajar' : 'Autobús';
    $('cam').querySelector('span')!.textContent = PLACES[place];
  },
  stats: (text) => ($('stats').textContent = text),
};

const code = (): Promise<typeof import('./game.ts')> => import('./game.ts');

async function play(): Promise<void> {
  if (screen === 'pausa') return show('juego');
  if (game) return game.restart(), show('juego');
  reached = 0;
  progress(0, 'Preparando el viaje…');
  show('carga');
  const quiet = facts();
  try {
    await new Promise((done) => setTimeout(done, still ? 0 : 480)); // que la pantalla termine de aparecer antes de ocupar el procesador
    const made = await (await code()).createGame({ mobile, still, settings, engine: params.get('motor') === 'WebGPU' && !mobile ? 'WebGPU' : 'WebGL', night: params.get('luz') }, $('lienzo'), ui);
    progress(1, 'Próxima parada: Big Ben');
    await new Promise((done) => setTimeout(done, still ? 0 : 650));
    game = made;
    game.apply(settings);
    paint();
    show('juego');
    say(mobile ? 'Palanca para andar · arrastra para mirar' : 'W A S D para andar · arrastra para mirar · E sube al autobús · Esc, pausa', 8);
  } catch (error) {
    console.error(error);
    fail(navigator.onLine ? (error instanceof Error ? error.message : String(error)) : 'No hay conexión a internet.');
  } finally {
    quiet();
  }
}

function wire(): void {
  $('play').onclick = () => {
    if (mobile) void fill(); // solo se puede pedir desde el propio toque
    void play();
  };
  document.querySelectorAll<HTMLElement>('[data-hoja]').forEach((b) => (b.onclick = () => openSheet(b.dataset['hoja']!, b)));
  $('cerrar').onclick = closeSheet;
  $('hoja').onclick = (e) => e.target === $('hoja') && closeSheet();
  $('salir').onclick = () => show('menu');
  $('recargar').onclick = () => location.reload();
  document.querySelectorAll<HTMLElement>('#calidad button').forEach((b) => (b.onclick = () => change({ quality: b.dataset['valor'] as Settings['quality'] })));
  $('mirada').oninput = () => change({ look: Number($<HTMLInputElement>('mirada').value) });
  $('ver-fps').onchange = () => change({ stats: $<HTMLInputElement>('ver-fps').checked });
  $('completa').onchange = () => void ($<HTMLInputElement>('completa').checked ? fill() : document.exitFullscreen?.());
  $('fila-calidad').hidden = mobile;
  $('fila-completa').hidden = standalone() || !canFill();
  // al posar el dedo, no al hacer clic: con la palanca pulsada, el móvil no envía el clic de un segundo dedo
  const press = (id: string, act: () => void): void => {
    $(id).onpointerdown = act;
    $(id).onclick = (e) => e.detail === 0 && act(); // teclado y lectores de pantalla
  };
  $('pausa').onclick = () => show('pausa');
  press('ride', () => game?.ride());
  press('cam', () => game?.look());
  press('run', () => $('run').setAttribute('aria-pressed', String(game?.run() ?? false)));
  addEventListener('keydown', (e) => {
    if (e.repeat) return;
    if (e.code === 'Escape') {
      if (!$('hoja').hidden) closeSheet();
      else if (screen === 'juego') show('pausa');
      else if (screen === 'pausa') show('juego');
    }
    if (screen !== 'juego') return;
    if (e.code === 'KeyE') game?.ride();
    if (e.code === 'KeyC') game?.look();
  });
  addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    install = e as unknown as { prompt(): Promise<unknown> };
    if (screen === 'menu') show('menu');
  });
  $('instalar').onclick = () => void install?.prompt().then(() => closeSheet());
  // que el móvil no amplíe ni seleccione; dentro de una hoja sí se puede desplazar
  for (const event of ['contextmenu', 'gesturestart', 'dblclick']) document.addEventListener(event, (e) => e.preventDefault());
  document.addEventListener('touchmove', (e) => !(e.target as Element).closest?.('.papel') && e.cancelable && e.preventDefault(), { passive: false });
}

/** Una imagen descodificada, para que no aparezca a trozos. */
async function picture(id: string, url: string): Promise<void> {
  const image = new Image();
  image.src = url;
  await image.decode().catch(() => undefined);
  $(id).style.backgroundImage = `url("${url}")`;
}

async function begin(): Promise<void> {
  body.classList.add(mobile ? 'tactil' : 'raton');
  body.classList.toggle('ios', ios);
  body.classList.toggle('quieto', still);
  wire();
  paint();
  if (still) return play();
  let done = 0;
  const jobs = [picture('foto-menu', nightUrl), picture('foto-carga', dayUrl), code(), new Promise((r) => setTimeout(r, 900))];
  await Promise.all(jobs.map(async (job) => {
    await job;
    $('avance-inicio').style.transform = `scaleX(${++done / jobs.length})`;
  }));
  await new Promise((r) => setTimeout(r, 250));
  show('menu');
}

begin().catch((error: unknown) => {
  console.error(error);
  fail(error instanceof Error ? error.message : String(error));
});
