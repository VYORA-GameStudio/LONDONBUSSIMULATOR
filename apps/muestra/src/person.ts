import { type Bone, Group, type Material, Matrix4, Mesh, Object3D, Quaternion, Vector3 } from 'three';
import driverUrl from '../../../assets-src/people/driver.glb?url';
import { groundShade } from './bus.ts';
import { load } from './load.ts';

/** Mide 1,69 m en el modelo; aquí, 1,77. */
const SIZE = 1.05;
const X = new Vector3(1, 0, 0);
const Z = new Vector3(0, 0, 1);
const FINGERS = ['indice', 'corazon', 'anular', 'menique', 'pulgar'] as const;
type Side = 'L' | 'R';
const SIDES: readonly Side[] = ['L', 'R'];

interface Joint {
  readonly bone: Bone;
  readonly parent: Joint | null;
  /** Postura en reposo, en los ejes del modelo. */
  readonly place: Vector3;
  readonly turn: Quaternion;
  /** Postura actual: giro respecto al reposo y sitio. */
  readonly spin: Quaternion;
  readonly at: Vector3;
}

/** Volante y pedales, en los ejes del autobús. */
export interface Cockpit {
  readonly wheel: Vector3;
  /** Hacia el conductor. */
  readonly axis: Vector3;
  readonly radius: number;
}

/** Una mano en el aro: ángulo del aro donde agarra, y el cambio de sitio si está en ello. */
interface Grip {
  angle: number;
  swap: { from: number; to: number; t: number } | null;
}

/** Hasta dónde acompaña cada mano al volante antes de soltarlo y volver a agarrar. */
const REACH = 0.95;
const SWAP = 0.34;

/** Personaje: anda por la calle y conduce, con brazos y piernas que llegan al volante y a los pedales. */
export class Person {
  readonly root = new Group();
  readonly #joints = new Map<string, Joint>();
  readonly #head: Object3D[] = [];
  readonly #shade: Mesh;
  readonly #grips: Record<Side, Grip> = { L: { angle: 0, swap: null }, R: { angle: 0, swap: null } };
  #wheel = 0;
  #stride = 0;
  #pace = 0;
  #breath = 0;

  private constructor(model: Group) {
    this.root.scale.setScalar(SIZE);
    this.root.add(model);
    this.root.updateMatrixWorld(true);
    const home = new Matrix4().copy(this.root.matrixWorld).invert();
    const walk = (o: Object3D, parent: Joint | null): void => {
      let joint = parent;
      if ((o as Bone).isBone) {
        const [place, turn, scale] = [new Vector3(), new Quaternion(), new Vector3()];
        new Matrix4().multiplyMatrices(home, o.matrixWorld).decompose(place, turn, scale);
        joint = { bone: o as Bone, parent, place, turn, spin: new Quaternion(), at: place.clone() };
        this.#joints.set(o.name, joint);
      }
      if (o instanceof Mesh) {
        o.frustumCulled = false; // la caja del reposo no vale para otras posturas
        o.receiveShadow = true;
        (o.material as Material).name ||= 'persona';
        if (o.name.startsWith('cabeza') || o.parent?.name.startsWith('cabeza_malla')) this.#head.push(o);
      }
      o.children.forEach((c) => walk(c, joint));
    };
    walk(model, null);
    this.#shade = groundShade([0.16, 0.13], 0.3, 0.6);
    this.root.add(this.#shade);
  }

  static async create(): Promise<Person> {
    return new Person(await load(driverUrl));
  }

  /** En primera persona la cabeza no se dibuja. */
  headless(on: boolean): void {
    for (const o of this.#head) o.visible = !on;
  }

  #j(name: string): Joint {
    const joint = this.#joints.get(name);
    if (!joint) throw new Error(`falta el hueso ${name}`);
    return joint;
  }

  /** Coloca un hueso donde lo deja su padre. */
  #follow(j: Joint, spin: Quaternion): void {
    if (j.parent) j.at.copy(j.place).sub(j.parent.place).applyQuaternion(j.parent.spin).add(j.parent.at);
    j.spin.copy(spin);
  }

  /** Lo que le ha faltado a algún brazo para llegar, en metros. */
  short = 0;

  /** Dos huesos hasta un punto; `pole` dice hacia dónde se dobla. */
  #reach(upper: Joint, lower: Joint, end: Joint, target: Vector3, pole: Vector3): void {
    this.#follow(upper, upper.spin);
    const [a, b] = [upper.place.distanceTo(lower.place), lower.place.distanceTo(end.place)];
    const way = V1.subVectors(target, upper.at);
    const d = Math.min(way.length(), (a + b) * 0.999);
    this.short = Math.max(this.short, (way.length() - d) * SIZE);
    way.normalize();
    const bend = V2.copy(pole).addScaledVector(way, -pole.dot(way)).normalize();
    const along = (a * a - b * b + d * d) / (2 * d);
    const out = Math.sqrt(Math.max(0, a * a - along * along));
    const knee = V3.copy(upper.at).addScaledVector(way, along).addScaledVector(bend, out);
    const tip = V4.copy(upper.at).addScaledVector(way, d);
    aim(upper, lower.place, V5.subVectors(knee, upper.at));
    this.#follow(lower, lower.spin);
    aim(lower, end.place, V5.subVectors(tip, lower.at));
  }

  /** Escribe la postura en los huesos. */
  #write(): void {
    for (const j of this.#joints.values()) {
      const parent = j.parent;
      // giro local = inverso del giro del padre por el propio, ambos en los ejes del modelo
      const world = Q1.copy(j.spin).multiply(j.turn);
      const above = parent ? Q2.copy(parent.spin).multiply(parent.turn) : j.bone.parent!.getWorldQuaternion(Q2).premultiply(this.root.getWorldQuaternion(Q3).invert());
      j.bone.quaternion.copy(above.invert().multiply(world));
      if (!parent) j.bone.position.copy(this.root.localToWorld(V1.copy(j.at))).applyMatrix4(M1.copy(j.bone.parent!.matrixWorld).invert());
    }
  }

  /** A pie: `pace` en m/s. */
  walk(dt: number, pace: number): void {
    this.#shade.visible = true;
    this.#pace += (pace - this.#pace) * Math.min(1, dt * 9);
    this.#breath += dt;
    const v = this.#pace;
    const run = Math.max(0, Math.min(1, (v - 2.2) / 2));
    const go = Math.min(1, v / 1.2);
    this.#stride += (dt * v * Math.PI) / (0.72 + 0.62 * run) ;
    const p = this.#stride;
    const swing = (0.46 + 0.26 * run) * go;
    const hips = this.#j('cadera');
    hips.at.copy(hips.place).setY(hips.place.y - 0.012 - (0.02 + 0.03 * run) * go * (0.5 + 0.5 * Math.cos(2 * p)) + 0.002 * Math.sin(this.#breath * 1.6));
    hips.spin.setFromAxisAngle(Y, 0.07 * go * Math.sin(p)).multiply(Q3.setFromAxisAngle(Z, 0.02 * go * Math.cos(p)));
    const lean = 0.03 * go + 0.13 * run;
    const spine = (name: string, twist: number, tilt: number): void => this.#follow(this.#j(name), Q1.setFromAxisAngle(Y, twist).multiply(Q3.setFromAxisAngle(X, tilt)));
    spine('abdomen', 0, lean * 0.5);
    spine('pecho', -0.08 * go * Math.sin(p), lean);
    spine('cuello', 0, lean * 0.6);
    spine('cabeza', 0, 0.02);
    SIDES.forEach((s, i) => {
      const phase = p + i * Math.PI;
      const out = s === 'L' ? 1 : -1;
      const forward = swing * Math.sin(phase);
      const knee = go * (0.12 + (0.75 + 0.55 * run) * Math.max(0, Math.cos(phase)) ** 1.5);
      const pose = (name: string, tilt: number, side: number): void => this.#follow(this.#j(`${name}_${s}`), Q1.setFromAxisAngle(X, tilt).multiply(Q3.setFromAxisAngle(Z, side)));
      pose('muslo', -forward - 0.05 * go, -0.055 * out);
      pose('pierna', -forward + knee, -0.075 * out);
      pose('pie', Math.max(-0.25, -forward * 0.7 + knee * 0.35) * go, 0);
      this.#follow(this.#j(`clavicula_${s}`), this.#j('pecho').spin);
      const arm = 0.8 * swing * Math.sin(phase) + lean;
      const elbow = 0.16 + 0.12 * go + 1.15 * run;
      pose('brazo', arm, -0.29 * out);
      pose('antebrazo', arm - elbow, -0.33 * out);
      pose('mano', arm - elbow, -0.22 * out);
      this.#curl(s, 0.42, 0.55);
    });
    this.#write();
  }

  /** Dobla los dedos hacia la palma: nudillos y segunda falange. El pulgar, menos. */
  #curl(s: Side, first: number, second: number, thumb = 0.15): void {
    const hand = this.#j(`mano_${s}`);
    const palm = V1.set(s === 'L' ? -1 : 1, 0, -0.15).normalize();
    for (const name of FINGERS) {
      const [a, b] = [this.#j(`${name}1_${s}`), this.#j(`${name}2_${s}`)];
      const axis = V2.subVectors(b.place, a.place).cross(palm).normalize();
      const k = name === 'pulgar' ? thumb : 1;
      this.#follow(a, Q1.copy(hand.spin).multiply(Q3.setFromAxisAngle(axis, first * k)));
      this.#follow(b, Q1.copy(hand.spin).multiply(Q3.setFromAxisAngle(axis, (first + second) * k)));
    }
  }

  /** Punto del autobús visto desde el modelo sentado. */
  #seen(p: Vector3): Vector3 {
    return p.sub(this.root.position).applyQuaternion(Q3.copy(this.root.quaternion).invert()).divideScalar(SIZE);
  }

  /** Al volante. `wheel`: giro del aro, positivo a la izquierda; `side`: aceleración lateral. */
  drive(dt: number, cockpit: Cockpit, wheel: number, throttle: number, brake: number, side: number, look: number): void {
    this.#shade.visible = false;
    this.#breath += dt;
    this.short = 0;
    const turn = wheel - this.#wheel;
    this.#wheel = wheel;
    const hips = this.#j('cadera');
    hips.at.set(0, 0, 0);
    hips.spin.setFromAxisAngle(X, -0.20);
    const sway = Math.max(-0.10, Math.min(0.10, side * 0.022));
    const spine = (name: string, tilt: number, roll: number, twist = 0): void => this.#follow(this.#j(name), Q1.setFromAxisAngle(Z, roll).multiply(Q3.setFromAxisAngle(Y, twist)).multiply(Q2.setFromAxisAngle(X, tilt)));
    spine('abdomen', -0.02, sway * 0.4);
    spine('pecho', 0.08 + 0.006 * Math.sin(this.#breath * 1.4), sway);
    spine('cuello', 0.02, sway * 0.6, look * 0.4);
    spine('cabeza', 0, 0, look);
    // brazos: cada mano va con el aro y, cuando no da más de sí, suelta y agarra más allá
    for (const s of SIDES) {
      const out = s === 'L' ? 1 : -1;
      const grip = this.#grips[s];
      const base = s === 'L' ? Math.PI - 0.22 : 0.22;
      if (!grip.swap) {
        grip.angle += turn;
        const other = this.#grips[s === 'L' ? 'R' : 'L'].swap;
        if (Math.abs(grip.angle) > REACH && !(other && other.t < 0.55)) grip.swap = { from: grip.angle, to: -Math.sign(grip.angle) * REACH * 0.62, t: 0 };
        else if (Math.abs(wheel) < 0.12 && Math.abs(turn) < 0.004 && Math.abs(grip.angle) > 0.3 && !other) grip.swap = { from: grip.angle, to: 0, t: 0 }; // con el volante recto, las manos vuelven a su sitio
      }
      let lift = 0;
      if (grip.swap) {
        const { swap } = grip;
        swap.t += dt / SWAP;
        const t = Math.min(1, swap.t);
        const e = t * t * (3 - 2 * t);
        grip.angle = swap.from + (swap.to - swap.from) * e;
        lift = Math.sin(Math.PI * t) * 0.075;
        if (t >= 1) grip.swap = null;
      }
      const a = base + grip.angle;
      // marco del aro en los ejes del modelo: `u` a la derecha y `v` hacia arriba del volante
      const { axis, radius } = cockpit;
      const toBus = (dir: Vector3): Vector3 => dir.applyQuaternion(Q3.copy(this.root.quaternion).invert());
      const u = new Vector3(1, 0, 0);
      const v = new Vector3().crossVectors(axis, u).normalize();
      const radial = new Vector3().addScaledVector(u, Math.cos(a)).addScaledVector(v, Math.sin(a));
      const tangent = new Vector3().crossVectors(axis, radial).multiplyScalar(-out); // hacia el pulgar
      const rim = this.#seen(new Vector3().copy(cockpit.wheel).addScaledVector(radial, radius).addScaledVector(axis, lift));
      const [r, t, n] = [toBus(radial.clone()), toBus(tangent.clone()), toBus(axis.clone())];
      // la palma apoya por fuera y por encima; los dedos rodean el aro por detrás
      const finger = new Vector3().addScaledVector(n, -0.80).addScaledVector(r, -0.34).addScaledVector(t, 0.36).normalize();
      const palm = new Vector3().addScaledVector(r, -1).addScaledVector(n, -0.25);
      palm.addScaledVector(finger, -palm.dot(finger)).normalize();
      const hand = this.#j(`mano_${s}`);
      frame(this.#rest(s), finger, palm, hand.spin);
      const wrist = rim.addScaledVector(palm, -0.036).addScaledVector(finger, -0.082);
      this.#follow(this.#j(`clavicula_${s}`), this.#j('pecho').spin);
      const keep = hand.spin.clone();
      this.#reach(this.#j(`brazo_${s}`), this.#j(`antebrazo_${s}`), hand, wrist, V6.set(out * 0.62, -1, -0.25));
      this.#follow(hand, keep);
      const open = 1 - lift / 0.075;
      this.#curl(s, 0.25 + 0.75 * open, 0.4 + 0.75 * open, 0.45);
    }
    // piernas: el pie derecho va del acelerador al freno
    const foot = (s: Side, x: number, y: number, z: number, tilt: number): void => {
      const [thigh, shin, ankle] = [this.#j(`muslo_${s}`), this.#j(`pierna_${s}`), this.#j(`pie_${s}`)];
      this.#follow(thigh, thigh.spin);
      this.#reach(thigh, shin, ankle, this.#seen(new Vector3(x, y, z)), V6.set(s === 'L' ? 0.25 : -0.12, 1, 0.5));
      this.#follow(ankle, Q1.setFromAxisAngle(X, tilt));
    };
    const onBrake = brake > 0.02 ? 1 : 0;
    this.#foot += (onBrake - this.#foot) * Math.min(1, dt * 12);
    foot('R', 0.725 - 0.155 * this.#foot, 0.655 - 0.012 * (throttle + brake), -7.77 - 0.018 * (throttle + brake), -0.50 + 0.22 * Math.max(throttle, brake));
    foot('L', 0.42, 0.605, -7.70, -0.22);
    this.#write();
  }
  #foot = 0;

  /** Ejes de la mano en reposo: hacia los dedos y hacia donde mira la palma. */
  #rest(s: Side): { finger: Vector3; palm: Vector3 } {
    const at = (name: string): Vector3 => this.#j(`${name}_${s}`).place;
    const finger = V1.copy(at('corazon1')).add(at('anular1')).multiplyScalar(0.5).sub(at('mano')).normalize();
    const across = V2.subVectors(at('indice1'), at('menique1'));
    const palm = V3.crossVectors(finger, across).normalize();
    if (palm.x * (s === 'L' ? -1 : 1) < 0) palm.negate();
    return { finger, palm };
  }

  /** Punto de vista del conductor, en los ejes de `root`: un palmo por detrás de los ojos, para que quepan en la imagen las manos y el salpicadero. Al mirar abajo o a un lado la cabeza se adelanta, y no se ve su propio cuello. */
  eyes(out: Vector3, yaw: number, pitch: number): Vector3 {
    const head = this.#j('cabeza');
    return out.set(0, 1.605, -0.02 + 0.17 * Math.max(0, Math.min(1, Math.max(-pitch - 0.25, Math.abs(yaw) * 0.6 - 0.35) * 2.2))).sub(head.place).applyQuaternion(head.spin).add(head.at).multiplyScalar(SIZE);
  }
}

const Y = new Vector3(0, 1, 0);
const [V1, V2, V3, V4, V5, V6] = [new Vector3(), new Vector3(), new Vector3(), new Vector3(), new Vector3(), new Vector3()] as const;
const [Q1, Q2, Q3] = [new Quaternion(), new Quaternion(), new Quaternion()] as const;
const M1 = new Matrix4();
const [REST, WANT] = [new Vector3(), new Vector3()] as const;

/** Gira un hueso para que apunte hacia `dir`, con el giro más corto desde el reposo. */
function aim(j: Joint, end: Vector3, dir: Vector3): void {
  j.spin.setFromUnitVectors(REST.subVectors(end, j.place).normalize(), WANT.copy(dir).normalize());
}

/** Giro que lleva un par de ejes perpendiculares a otro. */
function frame(rest: { finger: Vector3; palm: Vector3 }, finger: Vector3, palm: Vector3, out: Quaternion): void {
  const basis = (a: Vector3, b: Vector3): Matrix4 => new Matrix4().makeBasis(a, b, new Vector3().crossVectors(a, b));
  out.setFromRotationMatrix(basis(finger, palm).multiply(basis(rest.finger, rest.palm).transpose()));
}
