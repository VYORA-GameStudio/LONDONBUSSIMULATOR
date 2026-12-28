import type { Service } from '#service';
import { londonTime } from './ambience.ts';
import type { Rect } from './game.ts';
import { LINES, SERVICES, type Shift } from './shift.ts';

const KEY = 'lbs-conductor';
const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const saved = (): string => {
  try {
    const value = localStorage.getItem(KEY) ?? '';
    return /^\d{4}$/.test(value) ? value : '';
  } catch {
    return '';
  }
};
const short = (name: string): string => name.split(' / ')[0]!;

/** Pantalla del equipo de a bordo, ampliada: se inicia sesión, se elige la línea y se ve la ruta. */
export class Terminal {
  readonly #shift: Shift;
  readonly #root = $('terminal');
  readonly #page = $('pagina');
  #code = saved();
  #line: string | null = null;
  #from: Rect | null = null;
  #clock: ReturnType<typeof setInterval> | undefined;
  onclose: () => void = () => undefined;

  constructor(shift: Shift) {
    this.#shift = shift;
    this.#page.onclick = (e) => {
      const button = (e.target as Element).closest<HTMLElement>('[data-que]');
      if (button) this.#act(button.dataset['que']!, button.dataset['valor'] ?? '');
    };
    $('terminal-cerrar').onclick = () => this.close();
    $('velo').onclick = () => this.close();
    addEventListener('keydown', (e) => {
      if (!this.open || shift.driver) return;
      if (/^\d$/.test(e.key)) this.#act('cifra', e.key);
      if (e.key === 'Backspace') this.#act('borrar', '');
      if (e.key === 'Enter') this.#act('entrar', '');
    });
  }

  get open(): boolean {
    return this.#root.classList.contains('abierta');
  }

  /** Crece desde el sitio que ocupa en el salpicadero. */
  show(from: Rect): void {
    if (this.open) return;
    this.#from = from;
    this.#line = null;
    this.#paint();
    const tick = (): void => {
      const { hour, minute } = londonTime();
      $('terminal-hora').textContent = `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`;
    };
    tick();
    this.#clock = setInterval(tick, 5000);
    this.#root.style.transition = 'none';
    this.#shrink();
    this.#root.getBoundingClientRect(); // fija la salida antes de animar
    this.#root.style.transition = '';
    this.#root.style.transform = '';
    this.#root.classList.add('abierta');
    $('velo').classList.add('abierta');
  }

  #shrink(): void {
    const { offsetWidth: w, offsetHeight: h, offsetLeft: x, offsetTop: y } = this.#root;
    const from = this.#from ?? { x: innerWidth / 2, y: innerHeight, width: 40, height: 30 };
    const k = Math.max(0.05, from.width / w);
    this.#root.style.transform = `translate(${from.x + from.width / 2 - x - w / 2}px, ${from.y + from.height / 2 - y - h / 2}px) scale(${k})`;
  }

  close(): void {
    if (!this.open) return;
    clearInterval(this.#clock);
    this.#shrink();
    this.#root.classList.remove('abierta');
    $('velo').classList.remove('abierta');
    this.onclose();
  }

  #act(what: string, value: string): void {
    if (what === 'cifra' && this.#code.length < 4) this.#code += value;
    if (what === 'borrar') this.#code = this.#code.slice(0, -1);
    if (what === 'entrar' && this.#code.length === 4) {
      try {
        localStorage.setItem(KEY, this.#code);
      } catch {
        // sin sitio donde guardar: habrá que teclearlo otra vez
      }
      this.#shift.login(this.#code);
    }
    if (what === 'linea') this.#line = value;
    if (what === 'volver') this.#line = null;
    if (what === 'cambiar') this.#line = '';
    if (what === 'fin') this.#shift.stop();
    if (what === 'sentido') {
      this.#shift.start(SERVICES.find((s) => s.line === this.#line && s.way === value)!);
      this.#line = null;
      this.#paint();
      setTimeout(() => this.close(), 900); // da tiempo a ver que se ha aceptado
      return;
    }
    this.#paint();
  }

  #paint(): void {
    const { driver, service } = this.#shift;
    $('terminal-estado').textContent = driver ? `Conductor ${driver}` : 'Sin sesión';
    this.#page.innerHTML = !driver ? this.#login() : this.#line ? this.#ways(this.#line) : service && this.#line !== '' ? this.#route(service) : this.#lines();
  }

  #login(): string {
    const dots = [0, 1, 2, 3].map((i) => `<i>${this.#code[i] ?? ''}</i>`).join('');
    const keys = [...'123456789'].map((n) => `<button data-que="cifra" data-valor="${n}">${n}</button>`).join('');
    return `<div class="acceso"><div><h2>Inicia sesión</h2><p>Teclea tu número de conductor. Vale cualquiera de cuatro cifras y se recuerda.</p><div class="cifras" aria-label="Número de conductor">${dots}</div>
      <button class="principal" data-que="entrar" ${this.#code.length === 4 ? '' : 'disabled'}>Entrar</button></div>
      <div class="teclas">${keys}<button data-que="borrar" class="ancha">Borrar</button><button data-que="cifra" data-valor="0">0</button></div></div>`;
  }

  #lines(): string {
    const rows = LINES.map((line) => {
      const ways = SERVICES.filter((s) => s.line === line);
      const near = ways.reduce((n, s) => n + s.stops.filter((q) => q.zone).length, 0);
      return `<button data-que="linea" data-valor="${line}"><b>${line}</b><span>${ways.map((s) => short(s.to)).join(' – ')}<small>${near ? `${near} paradas en la zona` : 'Aún no pasa por la zona'}</small></span></button>`;
    }).join('');
    return `<h2>Elige la línea</h2><div class="lineas">${rows}</div><footer><button data-que="fin">Cerrar sesión</button></footer>`;
  }

  #ways(line: string): string {
    const ways = SERVICES.filter((s) => s.line === line);
    const rows = ways.map((s) => {
      const near = s.stops.filter((q) => q.zone);
      return `<button data-que="sentido" data-valor="${s.way}"><span>${short(s.to)}<small>${near.length ? `Desde ${short(near[0]!.name)}` : 'Solo cambia los rótulos'}</small></span></button>`;
    }).join('');
    const note = ways.some((s) => s.path) ? '' : '<p>La 17 va de Archway a London Bridge y no cruza lo que hay modelado: puedes llevar su rótulo, pero no tendrás paradas.</p>';
    return `<h2><b class="placa">${line}</b> ¿Hacia dónde?</h2><div class="lineas sentidos">${rows}</div>${note}<footer><button data-que="volver">Volver</button></footer>`;
  }

  #route(service: Service): string {
    const { trip } = this.#shift;
    const stops = trip ? trip.stops.map((s, i) => `<li class="${i < trip.next ? 'hecha' : i === trip.next ? 'toca' : ''}">${short(s.name)}${s.letter ? `<small>Parada ${s.letter}</small>` : ''}</li>`).join('') : '';
    return `<h2><b class="placa">${service.line}</b> ${short(service.to)}</h2>${trip ? `<ol class="ruta">${stops}</ol>` : '<p>Esta línea no cruza la zona modelada: solo llevas su rótulo.</p>'}
      <footer><button data-que="cambiar">Cambiar de línea</button><button data-que="fin">Cerrar sesión</button></footer>`;
  }
}
