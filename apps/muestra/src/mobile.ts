import { stickVector } from './stick.ts';
import { type Walker, capture } from './walker.ts';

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

  constructor(walker: Walker, actions: { view(step: number): void; follow(): void; fly(): void }) {
    this.#walker = walker;
    this.#stick();
    // al posar el dedo, no al hacer clic: con la palanca pulsada, el móvil no envía el clic de un segundo dedo
    const press = (id: string, act: () => void): void => {
      $(id).onpointerdown = act;
      $(id).onclick = (e) => e.detail === 0 && act(); // teclado y lectores de pantalla
    };
    press('run', () => $('run').setAttribute('aria-pressed', String((walker.running = !walker.running))));
    press('menu', () => $('menu').setAttribute('aria-pressed', String(document.body.classList.toggle('abierto'))));
    press('fly', () => actions.fly());
    press('ride', () => actions.follow());
    press('prev', () => actions.view(-1));
    press('next', () => actions.view(1));
    for (const [id, way] of [['up', 1], ['down', -1]] as const) {
      const button = $(id);
      button.onpointerdown = (e) => ((walker.rise = way), capture(button, e.pointerId));
      button.onpointerup = button.onpointercancel = button.onlostpointercapture = () => (walker.rise = 0);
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
    this.#guard();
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

  /** Que ningún gesto del navegador (deslizar, ampliar, seleccionar, volver atrás desde el borde) se cuele en el juego. */
  #guard(): void {
    const own = (e: Event): boolean => !(e.target as Element).closest?.('.panel, button, a');
    document.addEventListener('touchstart', (e) => own(e) && e.cancelable && e.preventDefault(), { passive: false });
    document.addEventListener('touchmove', (e) => !(e.target as Element).closest?.('.panel') && e.cancelable && e.preventDefault(), { passive: false });
    // sin dedos en la pantalla no puede quedar nada pulsado, aunque se haya perdido algún aviso
    for (const end of ['touchend', 'touchcancel'] as const) document.addEventListener(end, (e) => e.touches.length === 0 && this.#walker.release());
  }

  /** Refleja lo que cambia por otras vías: volar, seguir al autobús o cambiar de vista. */
  sync(view: string, following: boolean): void {
    if ($('place').textContent !== view) $('place').textContent = view;
    $('ride').setAttribute('aria-pressed', String(following));
    const flying = this.#walker.flying && !following;
    $('fly').setAttribute('aria-pressed', String(flying));
    document.body.classList.toggle('volando', flying);
  }

  /** Al girar, el iPhone avisa a veces antes de tener las medidas nuevas: se revisa en cada fotograma. */
  check(): void {
    if ($('gate').hidden !== this.playing) this.#gate();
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
    let rest = [0, 0] as [number, number]; // centro de la palanca en reposo
    const drop = (): void => {
      id = -1;
      this.#walker.stick = [0, 0];
      base.classList.remove('activa');
      base.style.transform = knob.style.transform = '';
    };
    zone.addEventListener('pointerdown', (e) => {
      if (id !== -1) return;
      id = e.pointerId;
      capture(zone, id);
      // la palanca acude a donde cae el pulgar
      base.style.transform = '';
      const box = base.getBoundingClientRect();
      rest = [box.x + box.width / 2, box.y + box.height / 2];
      from = [e.clientX, e.clientY];
      base.style.transform = `translate(${from[0] - rest[0]}px,${from[1] - rest[1]}px)`;
      base.classList.add('activa');
    });
    zone.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const pull = Math.hypot(e.clientX - from[0], e.clientY - from[1]);
      if (pull > RADIUS * 1.4) { // el centro sigue al pulgar: cambiar de sentido no obliga a volver hasta el principio
        const k = 1 - (RADIUS * 1.4) / pull;
        from = [from[0] + (e.clientX - from[0]) * k, from[1] + (e.clientY - from[1]) * k];
        base.style.transform = `translate(${from[0] - rest[0]}px,${from[1] - rest[1]}px)`;
      }
      const [x, y] = stickVector(e.clientX - from[0], e.clientY - from[1], RADIUS);
      this.#walker.stick = [x, -y];
      knob.style.transform = `translate(${x * RADIUS * 0.7}px,${y * RADIUS * 0.7}px)`;
    });
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) zone.addEventListener(end, (e) => e.pointerId === id && drop());
    this.#walker.onrelease = drop;
  }

  /** Que no se apague la pantalla mientras se juega. */
  async #stayAwake(): Promise<void> {
    await this.#awake?.release().catch(() => undefined);
    this.#awake = (await navigator.wakeLock?.request('screen').catch(() => null)) ?? null;
  }
}
