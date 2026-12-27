import { type BufferAttribute, type BufferGeometry, type Frustum, Float32BufferAttribute, Group, HalfFloatType, Mesh, MeshBasicMaterial, type Object3D, PerspectiveCamera, Shape, ShapeGeometry, Sphere, Vector3, WebGLRenderTarget } from 'three';
import type { Scene } from 'three';
import { texture } from './blinds.ts';
import type { BusModel } from './bus.ts';
import type { Engine } from './engine.ts';
import type { Cockpit } from './person.ts';

/** Vueltas que da el volante, a cada lado, con las ruedas a tope: 300°. */
export const WHEEL_TURN = (300 * Math.PI) / 180;
const LETTER = '"Barlow Semi Condensed", "Arial Narrow", sans-serif';
/** Espejos exteriores, en los ejes del autobús: centro de la luna, giro y hacia dónde mira. Medidas del modelo (fittings.py). */
const MIRRORS = [
  { at: new Vector3(-1.3832, 2.165, -8.7355), turn: 0.10, look: [-0.12, -0.14] },
  { at: new Vector3(1.3826, 2.105, -7.9055), turn: -0.12, look: [0.12, -0.14] },
] as const;
const [MIRROR_W, MIRROR_H] = [0.182, 0.4];

/** Lo que enseñan las pantallas. */
export interface Panel {
  readonly mph: number;
  readonly gear: 'D' | 'N' | 'R';
  readonly doors: boolean;
  readonly parked: boolean;
  readonly left: boolean;
  readonly right: boolean;
  /** De −1, recuperando energía, a 1, a plena potencia. */
  readonly power: number;
  readonly line: string | null;
  readonly to: string;
  readonly next: string;
  /** Metros hasta la parada que toca. */
  readonly distance: number;
}

interface Screen {
  readonly g: CanvasRenderingContext2D;
  readonly refresh: () => void;
  shown: string;
}

/** Puesto de conducción: volante, pedales, puerta, pantallas y retrovisores. */
export class Cab {
  readonly cockpit: Cockpit;
  /** Centro de la pantalla del equipo de a bordo y de la puerta del puesto, en los ejes del autobús. */
  readonly screen: Vector3;
  readonly door = new Vector3(0.13, 1.55, -7.4);
  readonly #wheel: Object3D;
  readonly #pedals: readonly [Object3D, Object3D];
  readonly #screens = new Map<string, Screen>();
  readonly #mirrors: { readonly target: WebGLRenderTarget; readonly camera: PerspectiveCamera; readonly mesh: Mesh }[];
  #turn = 0;

  constructor(model: BusModel, mobile: boolean) {
    const cabin = model.cabin!;
    const pivot = (name: string): { node: Object3D; at: Vector3; axis: Vector3 } => {
      const piece = cabin.getObjectByName(name);
      if (!piece) throw new Error(`falta la pieza ${name} (pipeline/blender/bus/build_interior.sh)`);
      const data = (piece.userData['pivote'] ? piece : piece.parent!).userData as { pivote: [number, number, number]; eje: [number, number, number] };
      const three = ([x, y, z]: readonly [number, number, number]): Vector3 => new Vector3(x, z, -y); // Blender apunta el morro hacia +Y
      const node = new Group();
      node.position.copy(three(data.pivote));
      const axis = three(data.eje);
      node.quaternion.setFromUnitVectors(new Vector3(0, 0, 1), axis);
      cabin.add(node);
      cabin.updateMatrixWorld(true);
      node.attach(piece);
      const spinner = new Group(); // gira sobre su Z, que es el eje de la pieza
      node.add(spinner);
      spinner.attach(piece);
      return { node: spinner, at: node.position, axis };
    };
    const wheel = pivot('volante');
    this.#wheel = wheel.node;
    this.cockpit = { wheel: wheel.at, axis: wheel.axis, radius: 0.222 };
    this.#pedals = [pivot('acelerador').node, pivot('freno').node];
    for (const [name, w, h] of [['pantalla_reloj', 512, 256], ['pantalla_equipo', 576, 384], ['pantalla_siguiente', 768, 160]] as const) {
      const canvas = Object.assign(document.createElement('canvas'), { width: w, height: h });
      const map = texture(canvas);
      const material = new MeshBasicMaterial({ map, toneMapped: false, fog: false });
      cabin.getObjectByName(name)!.traverse((o) => {
        if (!(o instanceof Mesh)) return;
        o.geometry = whole(o.geometry as BufferGeometry);
        o.material = material;
      });
      this.#screens.set(name, { g: canvas.getContext('2d')!, refresh: () => (map.needsUpdate = true), shown: '' });
    }
    this.screen = new Vector3(0.205, 1.21, -8.02);

    const size = mobile ? 150 : 260;
    this.#mirrors = MIRRORS.map(({ at, turn, look }) => {
      const target = new WebGLRenderTarget(size, Math.round((size * MIRROR_H) / MIRROR_W), { type: HalfFloatType, samples: mobile ? 0 : 4 });
      const camera = new PerspectiveCamera(54, MIRROR_W / MIRROR_H, 0.08, 260);
      const mesh = new Mesh(rounded(MIRROR_W, MIRROR_H), new MeshBasicMaterial({ map: target.texture, fog: false }));
      mesh.position.copy(at);
      mesh.rotation.y = turn;
      mesh.visible = false;
      const holder = new Group(); // la cámara cuelga de la caja y mira hacia atrás
      holder.position.copy(at);
      holder.add(camera);
      camera.rotation.set(Math.atan2(look[1], 1), Math.atan2(-look[0], -1), 0, 'YXZ');
      model.body.add(mesh, holder);
      return { target, camera, mesh };
    });
  }

  /** Posición del volante, positiva a la izquierda, y pedales de 0 a 1. */
  move(steer: number, throttle: number, brake: number): void {
    this.#wheel.rotation.z = steer * WHEEL_TURN;
    this.#pedals[0].rotation.z = throttle * 0.24;
    this.#pedals[1].rotation.z = brake * 0.24;
  }

  get cameras(): readonly PerspectiveCamera[] {
    return this.#mirrors.map((m) => m.camera);
  }

  /** Si alguno cae en la imagen. */
  reflects(seen: Frustum): boolean {
    return this.#mirrors.some(({ mesh }) => seen.intersectsSphere(BALL.set(mesh.getWorldPosition(BALL.center), 0.25)));
  }

  /** Un espejo por turno: refrescar los dos en cada fotograma costaría el triple. */
  reflect(engine: Engine, scene: Scene, both = false): void {
    for (const m of both ? this.#mirrors : [this.#mirrors[this.#turn++ % this.#mirrors.length]!]) {
      m.camera.updateWorldMatrix(true, false);
      const seen = this.#mirrors.map((q) => q.mesh.visible);
      for (const q of this.#mirrors) q.mesh.visible = false; // no se puede dibujar un espejo dentro de sí mismo
      engine.into(m.target, scene, m.camera);
      this.#mirrors.forEach((q, i) => (q.mesh.visible = seen[i]!));
    }
  }

  /** Los espejos solo se dibujan para quien los puede mirar. */
  set mirrors(on: boolean) {
    for (const m of this.#mirrors) m.mesh.visible = on;
  }

  #draw(name: string, key: string, paint: (g: CanvasRenderingContext2D, w: number, h: number) => void): void {
    const screen = this.#screens.get(name)!;
    if (screen.shown === key) return;
    screen.shown = key;
    const { width, height } = screen.g.canvas;
    screen.g.fillStyle = '#06080a';
    screen.g.fillRect(0, 0, width, height);
    paint(screen.g, width, height);
    screen.refresh();
  }

  show(p: Panel): void {
    const text = (g: CanvasRenderingContext2D, s: string, x: number, y: number, size: number, color: string, align: CanvasTextAlign = 'left', weight = 500, most = Infinity): void => {
      g.fillStyle = color;
      g.textAlign = align;
      do g.font = `${weight} ${size}px ${LETTER}`;
      while (g.measureText(s).width > most && --size > 12);
      g.fillText(s, x, y);
    };
    const mph = Math.round(p.mph * 2) / 2;
    const power = Math.round(p.power * 20) / 20;
    this.#draw('pantalla_reloj', [mph, power, p.gear, p.doors, p.parked, p.left, p.right, p.line].join(), (g, w, h) => {
      const [cx, cy, r] = [h / 2 + 4, h / 2 + 6, 104];
      const arc = (from: number, to: number, color: string, width: number): void => {
        g.strokeStyle = color;
        g.lineWidth = width;
        g.beginPath();
        g.arc(cx, cy, r, from, to);
        g.stroke();
      };
      const angle = (v: number): number => Math.PI * (0.75 + (1.5 * v) / 50);
      arc(angle(0), angle(50), '#28303a', 10);
      arc(angle(0), angle(Math.min(50, mph)), mph > 21 ? '#ff5a46' : '#f4f1e4', 10);
      for (let v = 0; v <= 50; v += 10) text(g, String(v), cx + Math.cos(angle(v)) * 78, cy + Math.sin(angle(v)) * 78 + 7, 20, '#8b949f', 'center');
      text(g, String(Math.round(mph)), cx, cy + 24, 76, '#ffffff', 'center', 700);
      text(g, 'mph', cx, cy + 50, 20, '#8b949f', 'center');
      // potencia: hacia arriba empuja, hacia abajo recupera
      const [bx, by, bh] = [270, 40, 176];
      g.fillStyle = '#1b2129';
      g.fillRect(bx, by, 16, bh);
      g.fillStyle = power < 0 ? '#4fd08a' : '#f4f1e4';
      g.fillRect(bx, by + bh * 0.66 - Math.max(0, power) * bh * 0.66, 16, Math.abs(power) * bh * (power < 0 ? 0.34 : 0.66));
      text(g, p.gear, 346, 170, 100, p.gear === 'R' ? '#ff5a46' : '#4fd08a', 'center', 700);
      p.line && text(g, p.line, 452, 160, 62, '#ffb21a', 'center', 700, 96);
      const lamp = (on: boolean, s: string, x: number, y: number, color: string): void => text(g, s, x, y, 26, on ? color : '#28303a', 'center', 700);
      lamp(p.left, '◀', 330, 44, '#4fd08a');
      lamp(p.right, '▶', 482, 44, '#4fd08a');
      lamp(p.doors, 'PUERTAS', 406, 42, '#ffb21a');
      lamp(p.parked, 'FRENO', 452, 78, '#ff5a46');
      g.strokeStyle = '#1b2129';
      g.lineWidth = 3;
      g.strokeRect(1.5, 1.5, w - 3, h - 3);
    });
    const far = !p.next ? '' : p.distance >= 1000 ? `${(p.distance / 1000).toFixed(1).replace('.', ',')} km` : `${Math.round(p.distance / 10) * 10} m`;
    this.#draw('pantalla_equipo', [p.line, p.to, p.next, far].join('|'), (g, w, h) => {
      g.fillStyle = '#c4121f';
      if (!p.line) {
        g.fillRect(0, 0, w, 104);
        text(g, 'Fuera de servicio', w / 2, 73, 62, '#ffffff', 'center', 700);
        g.fillStyle = '#f4f1e4';
        g.beginPath();
        g.roundRect(50, 158, w - 100, 156, 20);
        g.fill();
        text(g, 'Iniciar sesión', w / 2, 260, 78, '#0b0c0e', 'center', 700);
        return;
      }
      g.fillRect(0, 0, 170, 116);
      text(g, p.line, 85, 88, 92, '#ffffff', 'center', 700, 150);
      text(g, p.to, 190, 76, 50, '#f4f1e4', 'left', 700, w - 206);
      const [first, second] = (p.next || 'Fin de la zona').split(' / ');
      text(g, first!, 24, 196, 66, '#ffb21a', 'left', 700, w - 48);
      second && text(g, second, 24, 252, 44, '#f4f1e4', 'left', 500, w - 48);
      text(g, far, 24, h - 28, 78, '#ffffff', 'left', 700);
    });
    this.#draw('pantalla_siguiente', [p.line, p.to, p.next].join('|'), (g, w, h) => {
      text(g, p.line ? p.next.split(' / ')[0] || p.to : 'Out of Service', w / 2, h / 2 + 26, 78, '#ffab12', 'center', 700, w - 60);
    });
  }
}

const BALL = new Sphere();

/** La imagen entera en un cuadrilátero que traía un recorte de la lámina común. */
function whole(source: BufferGeometry): BufferGeometry {
  const geometry = source.clone();
  const uv = geometry.attributes['uv']!;
  const at = [...Array(uv.count).keys()].map((i) => [uv.getX(i), uv.getY(i)] as const);
  const [us, vs] = [at.map((q) => q[0]), at.map((q) => q[1])];
  const [u0, u1, v0, v1] = [Math.min(...us), Math.max(...us), Math.min(...vs), Math.max(...vs)];
  geometry.setAttribute('uv', new Float32BufferAttribute(at.flatMap(([u, v]) => [(u - u0) / (u1 - u0), (v - v0) / (v1 - v0)]), 2));
  return geometry;
}

/** Luna del espejo, de esquinas redondas y con la imagen del revés: la derecha se ve a la derecha. */
function rounded(w: number, h: number): BufferGeometry {
  const [x, y, r] = [w / 2, h / 2, 0.032];
  const shape = new Shape().moveTo(-x + r, -y).lineTo(x - r, -y).absarc(x - r, -y + r, r, -Math.PI / 2, 0).lineTo(x, y - r).absarc(x - r, y - r, r, 0, Math.PI / 2).lineTo(-x + r, y).absarc(-x + r, y - r, r, Math.PI / 2, Math.PI).lineTo(-x, -y + r).absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5);
  const geometry = new ShapeGeometry(shape, 5);
  const { position, uv } = geometry.attributes as Record<'position' | 'uv', BufferAttribute>;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.5 - position.getX(i) / w, 0.5 + position.getY(i) / h);
  return geometry;
}
