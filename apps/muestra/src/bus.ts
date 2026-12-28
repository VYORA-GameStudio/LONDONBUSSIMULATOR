import { Color, DataTexture, Group, LinearFilter, Mesh, MeshBasicMaterial, MeshStandardMaterial, PlaneGeometry, SpotLight, Vector3 } from 'three';
import type { BufferGeometry, Object3D } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import farUrl from '../../../assets-src/buses/lod1/exterior.glb?url';
import nearUrl from '../../../assets-src/buses/player/exterior.glb?url';
import cabinUrl from '../../../assets-src/buses/player/interior.glb?url';
import type { Blinds } from './blinds.ts';
import { load } from './load.ts';

const MOVING = /^(door_(front|middle|rear)_[ab]|(wheel|steer)_[FR][LR])$/;
const FAR = 55;
/** Desde fuera, el interior detallado se ve hasta aquí; más lejos basta el sencillo. */
const FURNISHED = 16;
/** Lo que sustituye el interior detallado. */
const PLAIN = /^(interior|light_saloon)$/;
const LIGHTS: Record<string, number> = {
  light_head: 0xfff4e0, light_drl: 0xeaf4ff, light_ind_L: 0xff5c05, light_ind_R: 0xff5c05, light_side: 0xff5c05, light_tail: 0xff0805,
  light_brake: 0xff0805, light_fog: 0xff0805, light_reverse: 0xfff6e8, light_saloon: 0xffe2b4,
};
/** Recorridos estimados: docs/etapa-1/autobus.md. */
const SWING: Record<string, number> = { door_front_a: Math.PI / 2, door_front_b: -Math.PI / 2, door_rear_a: Math.PI / 2, door_rear_b: (-70 * Math.PI) / 180 };
const SLIDE: Record<string, number> = { door_middle_a: -0.6, door_middle_b: 0.6 };

/** Lo que el modelo necesita saber del autobús para moverse. */
export interface BusLook {
  readonly spin: number;
  readonly steer: number;
  readonly doors: number;
  readonly braking: boolean;
  readonly reverse: boolean;
  /** Intermitentes encendidos en este instante. */
  readonly left: boolean;
  readonly right: boolean;
}

/** Oclusión bajo un cuerpo: oscurece el suelo al que no llega el cielo. `half`: media planta; `soft`: cuánto se difumina. */
export function groundShade(half: readonly [number, number], soft: number, dark: number): Mesh {
  const [w, h] = [64, 160];
  const [width, length] = half.map((q) => 2 * (q + soft)) as [number, number];
  const data = new Uint8Array(w * h * 4);
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      const outside = Math.hypot(Math.max(0, Math.abs((i + 0.5) / w - 0.5) * width - half[0]), Math.max(0, Math.abs((j + 0.5) / h - 0.5) * length - half[1]));
      data[(j * w + i) * 4 + 3] = 255 * dark * Math.max(0, 1 - outside / soft) ** 2.2;
    }
  }
  const map = Object.assign(new DataTexture(data, w, h), { magFilter: LinearFilter, minFilter: LinearFilter, needsUpdate: true });
  const mesh = new Mesh(new PlaneGeometry(width, length), new MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -12 }));
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.02;
  mesh.renderOrder = 1;
  return mesh;
}

/** Aspecto del autobús: agrupa lo fijo por material y mueve ruedas, puertas y luces. */
export class BusModel {
  readonly root = new Group();
  /** Caja y salón: se inclinan sobre las ruedas. Lo que va a bordo cuelga de aquí. */
  readonly body = new Group();
  readonly #near: Group;
  readonly #far: Group;
  readonly #parts = new Map<string, Object3D[]>();
  readonly #home = new Map<Object3D, readonly [number, number]>();
  readonly #materials = new Map<string, MeshStandardMaterial[]>();
  readonly #beam = new SpotLight(0xfff0d8, 420, 48, 0.62, 0.7, 1.6);
  #night = false;
  readonly #plain: Object3D[];
  readonly #wheelsNear = new Group();
  readonly #wheelsFar = new Group();
  #cast = true;
  #cabin: Group | null = null;
  static #source: Promise<Group> | null = null;

  private constructor(near: Group, far: Group) {
    this.#near = this.#assemble(near);
    this.#far = this.#assemble(far);
    this.#plain = this.#near.children.filter((o) => PLAIN.test(o.name));
    this.#beam.position.set(0, 0.8, -8.75);
    this.#beam.target.position.set(0, 0, -24);
    const shade = groundShade([1, 5.35], 1.15, 0.86);
    shade.position.z = -2.995;
    this.body.add(this.#near, this.#far, this.#beam, this.#beam.target);
    this.root.add(shade, this.body);
    // las ruedas no se inclinan con la caja
    for (const root of [this.#near, this.#far]) for (const o of [...root.children]) if (/^(wheel|steer)_/.test(o.name)) {
      const holder = root === this.#near ? this.#wheelsNear : this.#wheelsFar;
      holder.add(o);
    }
    this.root.add(this.#wheelsNear, this.#wheelsFar);
    this.night(false);
  }

  static async create(): Promise<BusModel> {
    const [near, far] = await Promise.all([load(nearUrl), load(farUrl)]);
    return new BusModel(near, far);
  }

  /** Rótulos de destino: las mismas imágenes en las dos versiones. */
  show(blinds: Blinds): void {
    for (const [name, map] of Object.entries(blinds)) for (const m of this.#materials.get(name) ?? []) {
      m.map = m.emissiveMap = map;
      m.needsUpdate = true;
    }
  }

  /** Con el cielo cubierto basta la sombra difusa de debajo: así no hay que rehacer las sombras en cada fotograma. */
  castShadows(on: boolean): void {
    for (const root of [this.#near, this.#far, this.#wheelsNear, this.#wheelsFar]) root.traverse((o) => (o.castShadow &&= on));
    this.#cast = on;
  }

  #assemble(source: Group): Group {
    const root = source.clone();
    const out = new Group();
    const own = new Map<string, MeshStandardMaterial>();
    const material = (m: MeshStandardMaterial): MeshStandardMaterial => {
      const known = own.get(m.name);
      if (known) return known;
      const copy = m.clone();
      const light = LIGHTS[m.name];
      if (light !== undefined) copy.emissive = new Color(light);
      if (m.name === 'interior') Object.assign(copy, { emissive: new Color(0xffd9a8), emissiveMap: copy.map });
      if (copy.transparent) copy.depthWrite = false;
      own.set(m.name, copy);
      this.#materials.set(m.name, [...(this.#materials.get(m.name) ?? []), copy]);
      return copy;
    };
    root.updateMatrixWorld(true);
    const fixed = new Map<string, { material: MeshStandardMaterial; pieces: BufferGeometry[] }>();
    const moving: Object3D[] = [];
    const walk = (node: Object3D): void => {
      if (MOVING.test(node.name)) return void moving.push(node);
      if (node instanceof Mesh) {
        const geometry = (node.geometry as BufferGeometry).clone().applyMatrix4(node.matrixWorld);
        const m = material(node.material as MeshStandardMaterial);
        const key = `${m.name}|${Object.keys(geometry.attributes).sort().join()}`;
        const entry = fixed.get(key) ?? { material: m, pieces: [] };
        entry.pieces.push(geometry);
        fixed.set(key, entry);
      }
      node.children.forEach(walk);
    };
    walk(root);
    for (const { material: m, pieces } of fixed.values()) {
      const mesh = new Mesh(mergeGeometries(pieces) ?? pieces[0], m);
      mesh.name = m.name;
      mesh.castShadow = /^(red|roof|black|rubber|interior)$/.test(m.name);
      mesh.receiveShadow = true;
      if (m.transparent) mesh.renderOrder = 2;
      out.add(mesh);
    }
    for (const node of moving) {
      out.attach(node);
      node.traverse((o) => {
        if (MOVING.test(o.name)) this.#parts.set(o.name, [...(this.#parts.get(o.name) ?? []), o]);
        if (!(o instanceof Mesh)) return;
        o.material = material(o.material as MeshStandardMaterial);
        o.castShadow = /^(tyre|rubber)$/.test((o.material as MeshStandardMaterial).name);
        o.receiveShadow = true;
        if ((o.material as MeshStandardMaterial).transparent) o.renderOrder = 2;
      });
      this.#home.set(node, [node.position.x, node.position.z]);
    }
    return out;
  }

  #glow(name: string, intensity: number): void {
    for (const m of this.#materials.get(name) ?? []) m.emissiveIntensity = intensity;
  }

  night(on: boolean): void {
    this.#night = on;
    this.#beam.visible = on;
    this.#glow('light_head', on ? 9 : 0.25);
    this.#glow('light_drl', on ? 2.5 : 1.8);
    this.#glow('light_saloon', on ? 3.2 : 0.7);
    this.#glow('light_side', on ? 1.2 : 0);
    this.#glow('interior', on ? 0.42 : 0.03);
    this.#glow('bus_foco', on ? 3.4 : 1.6);
    this.#glow('bus_pantalla', on ? 1.1 : 0.9);
    for (const name of ['bus_liso', 'bus_tela', 'bus_suelo']) this.#glow(name, on ? 0.34 : 0.05); // los focos del salón
    this.#glow('bus_dorado', on ? 0.12 : 0.02);
    for (const name of ['blind_front', 'blind_side', 'blind_rear']) this.#glow(name, on ? 1.4 : 1);
    for (const name of ['light_fog', 'light_reverse', 'light_ind_L', 'light_ind_R']) this.#glow(name, 0);
  }

  /** Interior detallado, si ya ha llegado. */
  get cabin(): Group | null {
    return this.#cabin;
  }

  /** Trae el interior detallado. */
  async furnish(): Promise<void> {
    if (this.#cabin) return;
    const source = await (BusModel.#source ??= load(cabinUrl));
    if (this.#cabin) return;
    const cabin = source.clone();
    cabin.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      const m = (o.material = (o.material as MeshStandardMaterial).clone()) as MeshStandardMaterial;
      this.#materials.set(m.name, [...(this.#materials.get(m.name) ?? []), m]);
      o.receiveShadow = true;
      o.castShadow = this.#cast && /^bus_(liso|tela)$/.test(m.name);
      m.envMapIntensity = 0.7; // dentro no se refleja el cielo entero
      if (m.map) m.map.anisotropy = 8;
      if (/^bus_(liso|tela|suelo|dorado)$/.test(m.name)) Object.assign(m, { emissive: new Color(0xffe2ba), emissiveMap: m.map });
      if (m.transparent) Object.assign(m, { depthWrite: false }) && (o.renderOrder = 1);
    });
    cabin.visible = false;
    this.#near.add((this.#cabin = cabin));
    this.night(this.#night);
  }

  /** Centro de cada rueda en el mundo, para comprobar que apoya. */
  wheels(): Vector3[] {
    this.root.updateMatrixWorld(true);
    return ['FL', 'FR', 'RL', 'RR'].map((w) => this.#parts.get(`wheel_${w}`)![0]!.getWorldPosition(new Vector3()));
  }

  /** Lleva al modelo el estado del autobús y elige versión según la distancia a la cámara. */
  apply(bus: BusLook, distance: number, inside = false): void {
    this.#near.visible = this.#wheelsNear.visible = distance < FAR;
    this.#far.visible = this.#wheelsFar.visible = !this.#near.visible;
    if (distance < FURNISHED * 2) void this.furnish();
    const furnished = !!this.#cabin && (inside || distance < FURNISHED);
    if (this.#cabin) this.#cabin.visible = furnished;
    for (const o of this.#plain) o.visible = !furnished;
    for (const m of this.#materials.get('glass') ?? []) m.opacity = inside ? 0.1 : 0.5; // desde dentro el tinte apenas se nota
    const each = (name: string, edit: (o: Object3D) => void): void => this.#parts.get(name)?.forEach(edit);
    for (const axle of ['F', 'R']) for (const side of ['L', 'R']) each(`wheel_${axle}${side}`, (o) => (o.rotation.x = -bus.spin));
    for (const side of ['L', 'R']) each(`steer_F${side}`, (o) => (o.rotation.y = bus.steer));
    for (const [name, angle] of Object.entries(SWING)) each(name, (o) => (o.rotation.y = angle * bus.doors));
    for (const [name, reach] of Object.entries(SLIDE)) {
      each(name, (o) => {
        const [x, z] = this.#home.get(o)!;
        o.position.x = x - 0.09 * Math.min(1, bus.doors * 6);
        o.position.z = z + reach * Math.max(0, (bus.doors - 0.12) / 0.88);
      });
    }
    this.#glow('light_tail', bus.braking ? 5 : this.#night ? 1.1 : 0.1);
    this.#glow('light_brake', bus.braking ? 5 : 0);
    this.#glow('light_reverse', bus.reverse ? 3 : 0);
    this.#glow('light_ind_L', bus.left ? 6 : 0);
    this.#glow('light_ind_R', bus.right ? 6 : 0);
  }
}
