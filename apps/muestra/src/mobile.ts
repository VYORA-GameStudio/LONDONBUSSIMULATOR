import { stickVector } from './stick.ts';
import type { Walker } from './walker.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const RADIUS = 56;

type FullscreenRoot = HTMLElement & { webkitRequestFullscreen?: () => Promise<void> | void };
const root = document.documentElement as FullscreenRoot;
const standalone = (): boolean => matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true;
const canFill = (): boolean => Boolean(root.requestFullscreen ?? root.webkitRequestFullscreen);
const filled = (): boolean => Boolean(document.fullscreenElement) || standalone();

/** Pantalla completa y giro a horizontal. Safari de iPhone puede no permitirlo: entonces manda el giro del usuario. */
async function fill(): Promise<void> {
  try {
    await (root.requestFullscreen ? root.requestFullscreen({ navigationUI: 'hide' }) : root.webkitRequestFullscreen?.());
    await (screen.orientation as ScreenOrientation & { lock?: (to: string) => Promise<void> }).lock?.('landscape');
  } catch {
    // sin permiso o sin soporte: se juega igual, en horizontal y con la barra del navegador
  }
}

/** Palanca, botones y puerta de entrada del móvil. */
export class MobileUi {
  readonly #walker: Walker;
  #started = false;
  #awake: { release(): Promise<void> } | null = null;

  constructor(walker: Walker, actions: { view(step: number): void; follow(): void }) {
    this.#walker = walker;
    this.#stick();
    const toggle = (id: string, edit: () => boolean): void => {
      $(id).onclick = () => $(id).setAttribute('aria-pressed', String(edit()));
    };
    toggle('run', () => (walker.running = !walker.running));
    toggle('menu', () => document.body.classList.toggle('abierto'));
    $('fly').onclick = () => (walker.flying = !walker.flying);
    $('ride').onclick = () => actions.follow();
    $('prev').onclick = () => actions.view(-1);
    $('next').onclick = () => actions.view(1);
    for (const [id, way] of [['up', 1], ['down', -1]] as const) {
      const button = $(id);
      button.onpointerdown = (e) => (button.setPointerCapture(e.pointerId), (walker.rise = way));
      button.onlostpointercapture = () => (walker.rise = 0);
    }
    $('fill').onclick = () => void (document.fullscreenElement ? document.exitFullscreen() : fill());
    $('play').onclick = async () => {
      this.#started = true;
      const full = fill();
      this.#gate(); // sin esperar: si la pantalla completa se atasca, se juega igual
      void this.#stayAwake();
      await full;
      this.#gate();
    };
    const gate = (): void => this.#gate();
    for (const event of ['resize', 'orientationchange']) addEventListener(event, gate);
    document.addEventListener('fullscreenchange', gate);
    document.addEventListener('visibilitychange', () => !document.hidden && this.#started && void this.#stayAwake());
    for (const event of ['contextmenu', 'gesturestart', 'dblclick']) document.addEventListener(event, (e) => e.preventDefault());
    $('hint').textContent = canFill() || standalone() ? '' : 'En iPhone, para ocultar la barra del navegador: Compartir → Añadir a pantalla de inicio, y ábrelo desde ahí.';
    gate();
  }

  /** Solo se juega en horizontal. */
  get playing(): boolean {
    return this.#started && innerWidth > innerHeight;
  }

  /** Refleja lo que cambia por otras vías: volar, seguir al autobús o cambiar de vista. */
  sync(view: string, following: boolean): void {
    if ($('place').textContent !== view) $('place').textContent = view;
    $('ride').setAttribute('aria-pressed', String(following));
    const flying = this.#walker.flying && !following;
    $('fly').setAttribute('aria-pressed', String(flying));
    document.body.classList.toggle('volando', flying);
  }

  #gate(): void {
    const upright = innerHeight >= innerWidth;
    $('gate').hidden = this.playing;
    $('turn').hidden = !upright;
    $('play').textContent = this.#started ? 'Continuar' : 'Jugar a pantalla completa';
    $('fill').hidden = standalone() || !canFill();
    $('fill').setAttribute('aria-pressed', String(filled()));
    if (!this.playing) this.#walker.release();
  }

  #stick(): void {
    const zone = $('zone');
    const base = $('stick');
    const knob = $('knob');
    let id = -1;
    let from = [0, 0] as [number, number];
    const drop = (): void => {
      id = -1;
      this.#walker.stick = [0, 0];
      base.classList.remove('activa');
      base.style.transform = knob.style.transform = '';
    };
    zone.addEventListener('pointerdown', (e) => {
      if (id !== -1) return;
      id = e.pointerId;
      zone.setPointerCapture(id);
      // la palanca acude a donde cae el pulgar
      const rest = base.getBoundingClientRect();
      from = [e.clientX, e.clientY];
      base.style.transform = `translate(${e.clientX - rest.x - rest.width / 2}px,${e.clientY - rest.y - rest.height / 2}px)`;
      base.classList.add('activa');
    });
    zone.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const [x, y] = stickVector(e.clientX - from[0], e.clientY - from[1], RADIUS);
      this.#walker.stick = [x, -y];
      knob.style.transform = `translate(${x * RADIUS * 0.7}px,${y * RADIUS * 0.7}px)`;
    });
    zone.addEventListener('lostpointercapture', (e) => e.pointerId === id && drop());
    this.#walker.onrelease = drop;
  }

  /** Que no se apague la pantalla mientras se juega. */
  async #stayAwake(): Promise<void> {
    await this.#awake?.release().catch(() => undefined);
    this.#awake = (await navigator.wakeLock?.request('screen').catch(() => null)) ?? null;
  }
}
