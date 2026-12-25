import { Glb } from './glb.ts';

/** Cotas publicadas por TfL en el contrato con Wrightbus (rev. D), en milímetros. */
export const OFFICIAL = {
  largo: 11232,
  ancho: 2520,
  'ancho con espejos': 2970,
  alto: 4420,
  'distancia entre ejes': 6000,
  'voladizo delantero': 2611,
  'voladizo trasero': 2621,
  'escalón puerta 1': 315,
  'escalón puerta 2': 315,
  'escalón puerta 3': 335,
} as const;

export const TOLERANCE_MM = 20;

export interface Measure {
  readonly name: string;
  readonly official: number;
  readonly model: number;
  readonly error: number;
}

const BODY = ['body', 'glass', 'roof_pod'];

/** Mide el GLB. En Three.js: Y arriba, morro hacia −Z, +X lado del conductor. */
export function measureBus(path: string): Measure[] {
  const g = new Glb(path);
  const body = g.box(BODY);
  const all = g.box([...BODY, 'mirror_L', 'mirror_R']);
  const front = g.origin('wheel_FL')[2];
  const rear = g.origin('wheel_RL')[2];
  const sill = (door: string): number => g.box([door]).max[1];
  const model: Record<keyof typeof OFFICIAL, number> = {
    largo: body.max[2] - body.min[2],
    ancho: body.max[0] - body.min[0],
    'ancho con espejos': all.max[0] - all.min[0],
    alto: body.max[1],
    'distancia entre ejes': rear - front,
    'voladizo delantero': front - body.min[2],
    'voladizo trasero': body.max[2] - rear,
    'escalón puerta 1': sill('step_1'),
    'escalón puerta 2': sill('step_2'),
    'escalón puerta 3': sill('step_3'),
  };
  return Object.entries(OFFICIAL).map(([name, official]) => {
    const mm = model[name as keyof typeof OFFICIAL] * 1000;
    return { name, official, model: Math.round(mm * 10) / 10, error: Math.round((mm - official) * 10) / 10 };
  });
}

/** Altura más baja de cada rueda, en milímetros sobre el suelo. */
export function wheelContact(path: string): Record<string, number> {
  const g = new Glb(path);
  return Object.fromEntries(['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'].map((w) => [w, Math.round(g.box([w]).min[1] * 10000) / 10]));
}

// node pipeline/validate/bus.ts [ruta]: imprime la tabla para la documentación
if (process.argv[1]?.endsWith('bus.ts')) {
  const path = process.argv[2] ?? 'assets-src/buses/player/exterior.glb';
  console.log('| Cota | Oficial (mm) | Modelo (mm) | Error (mm) |\n|---|---|---|---|');
  for (const m of measureBus(path)) console.log(`| ${m.name} | ${m.official} | ${m.model} | ${m.error} |`);
  console.log(wheelContact(path));
}
