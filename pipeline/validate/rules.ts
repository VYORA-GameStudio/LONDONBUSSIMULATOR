import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

export interface Problem {
  readonly file: string;
  readonly message: string;
}

/** Ficheros del repositorio (con seguimiento o nuevos), sin los ignorados. */
export function listFiles(root: string): string[] {
  const out = execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { cwd: root, encoding: 'utf8' });
  return out.split('\0').filter((f) => f && existsSync(join(root, f)));
}

// ---------------------------------------------------------------- Licencias

const ASSET = /\.(glb|gltf|blend|fbx|obj|png|jpe?g|webp|ktx2|hdr|exr|tiff?|svg|wav|mp3|ogg|m4a|flac|mp4|woff2?|ttf|otf|csv|parquet|geojson|pbf|bin)$/i;

/** Solo licencias que permiten modificar y redistribuir, también con uso comercial. */
export const ALLOWED_LICENSES = new Set([
  'CC0-1.0',
  'CC-BY-3.0',
  'CC-BY-4.0',
  'OGL-UK-2.0',
  'OGL-UK-3.0',
  'ODbL-1.0',
  'OFL-1.1',
  'LicenseRef-TfL-Open-Data',
  'LicenseRef-LBS-Original',
]);

const REQUIRED = ['title', 'author', 'source', 'license', 'checkedOn'] as const;

/** Cada activo necesita al lado una ficha `<activo>.license.json`. */
export function checkLicenses(root: string, files: readonly string[]): Problem[] {
  const problems: Problem[] = [];
  const known = new Set(files);
  for (const file of files.filter((f) => ASSET.test(f))) {
    const card = `${file}.license.json`;
    if (!known.has(card)) {
      problems.push({ file, message: 'activo sin ficha de licencia (.license.json)' });
      continue;
    }
    let data: Record<string, unknown>;
    try {
      data = JSON.parse(readFileSync(join(root, card), 'utf8')) as Record<string, unknown>;
    } catch {
      problems.push({ file: card, message: 'JSON no válido' });
      continue;
    }
    for (const key of REQUIRED) {
      if (typeof data[key] !== 'string' || !data[key].trim()) problems.push({ file: card, message: `falta «${key}»` });
    }
    if (typeof data['license'] === 'string' && !ALLOWED_LICENSES.has(data['license'])) {
      problems.push({ file: card, message: `licencia no admitida: ${data['license']}` });
    }
    if (typeof data['checkedOn'] === 'string' && !/^\d{4}-\d{2}-\d{2}$/.test(data['checkedOn'])) {
      problems.push({ file: card, message: 'checkedOn debe ser AAAA-MM-DD' });
    }
  }
  return problems;
}

// ------------------------------------------------------------- Presupuestos

export const MAX_FILE_MB = 10;

export interface AssetBudget {
  /** Prefijo de ruta al que se aplica; gana el más largo. */
  readonly prefix: string;
  readonly maxTriangles: number;
  readonly maxMB: number;
  readonly requiredNodes?: readonly string[];
}

export function glbStats(buffer: Buffer): { triangles: number; nodes: string[] } {
  if (buffer.length < 20 || buffer.readUInt32LE(0) !== 0x46546c67) throw new Error('no es un GLB');
  if (buffer.readUInt32LE(16) !== 0x4e4f534a) throw new Error('GLB sin bloque JSON');
  const json = JSON.parse(buffer.toString('utf8', 20, 20 + buffer.readUInt32LE(12))) as {
    accessors?: { count: number }[];
    meshes?: { primitives: { mode?: number; indices?: number; attributes: Record<string, number> }[] }[];
    nodes?: { name?: string; mesh?: number }[];
  };
  const perMesh = (json.meshes ?? []).map((mesh) =>
    mesh.primitives.reduce((sum, p) => {
      const count = json.accessors?.[p.indices ?? p.attributes['POSITION'] ?? -1]?.count ?? 0;
      const mode = p.mode ?? 4;
      return sum + (mode === 4 ? count / 3 : mode === 5 || mode === 6 ? Math.max(0, count - 2) : 0);
    }, 0),
  );
  const nodes = json.nodes ?? [];
  return {
    // Por nodo: una malla usada dos veces cuesta el doble al dibujar.
    triangles: nodes.reduce((sum, n) => sum + (n.mesh === undefined ? 0 : (perMesh[n.mesh] ?? 0)), 0),
    nodes: nodes.flatMap((n) => (n.name ? [n.name] : [])),
  };
}

export function checkBudgets(root: string, files: readonly string[], budgets: readonly AssetBudget[]): Problem[] {
  const problems: Problem[] = [];
  for (const file of files) {
    const mb = statSync(join(root, file)).size / 1024 ** 2;
    if (mb > MAX_FILE_MB) problems.push({ file, message: `${mb.toFixed(1)} MB: supera el máximo de ${MAX_FILE_MB} MB por fichero` });
    if (!/\.glb$/i.test(file)) continue;
    const budget = budgets.filter((b) => file.startsWith(b.prefix)).sort((a, b) => b.prefix.length - a.prefix.length)[0];
    if (!budget) {
      problems.push({ file, message: 'GLB fuera de las carpetas con presupuesto (pipeline/validate/budgets.json)' });
      continue;
    }
    try {
      const stats = glbStats(readFileSync(join(root, file)));
      if (stats.triangles > budget.maxTriangles) problems.push({ file, message: `${stats.triangles} triángulos: máximo ${budget.maxTriangles}` });
      if (mb > budget.maxMB) problems.push({ file, message: `${mb.toFixed(1)} MB: máximo ${budget.maxMB}` });
      for (const name of budget.requiredNodes ?? []) {
        if (!stats.nodes.includes(name)) problems.push({ file, message: `falta la pieza «${name}»` });
      }
    } catch (error) {
      problems.push({ file, message: `GLB ilegible: ${(error as Error).message}` });
    }
  }
  return problems;
}

// ------------------------------------------------------------- Arquitectura

const SIMULATION = ['roads', 'physics', 'vehicles', 'traffic', 'people', 'service'];
const PRESENTATION = ['render', 'audio', 'ui', 'environment', 'world'];
const DEPENDENCIES: Readonly<Record<string, readonly string[]>> = {
  core: [],
  config: ['core'],
  roads: ['core', 'config'],
  physics: ['core', 'config', 'roads'],
  vehicles: ['core', 'config', 'physics'],
  traffic: ['core', 'config', 'roads', 'physics', 'vehicles'],
  people: ['core', 'config', 'roads', 'vehicles'],
  service: ['core', 'config', 'roads', 'vehicles', 'people'],
  environment: ['core', 'config'],
  world: ['core', 'config', 'roads'],
  render: ['core', 'config', 'world', 'environment', ...SIMULATION],
  audio: ['core', 'config', 'environment', ...SIMULATION],
  ui: ['core', 'config', 'environment', ...SIMULATION],
};
const MAX_LINES = 500;

export function checkArchitecture(root: string, files: readonly string[]): Problem[] {
  const problems: Problem[] = [];
  for (const file of files) {
    const match = /^packages\/([^/]+)\/(src|test)\/.*\.ts$/.exec(file);
    if (!match) continue;
    const pkg = match[1]!;
    const allowed = DEPENDENCIES[pkg];
    if (!allowed) {
      problems.push({ file, message: `módulo «${pkg}» sin dependencias declaradas en rules.ts` });
      continue;
    }
    const source = readFileSync(join(root, file), 'utf8');
    const lines = source.split('\n').length;
    if (lines > MAX_LINES) problems.push({ file, message: `${lines} líneas: máximo ${MAX_LINES}` });
    for (const m of source.matchAll(/(?:\bfrom|\bimport)\s*\(?\s*['"]([^'"]+)['"]/g)) {
      const target = m[1]!;
      if (/^three(\/|$)/.test(target) && !PRESENTATION.includes(pkg)) {
        problems.push({ file, message: `«${pkg}» no puede importar Three.js` });
      } else if (target.startsWith('#')) {
        const other = target.slice(1).split('/')[0]!;
        if (other !== pkg && !allowed.includes(other)) problems.push({ file, message: `«${pkg}» no puede depender de «${other}»` });
      } else if (target.startsWith('.')) {
        const resolved = join(file, '..', target);
        if (!resolved.startsWith(`packages/${pkg}/`)) problems.push({ file, message: `importa fuera de su módulo: usa «#nombre» en lugar de ${target}` });
      }
    }
    if (SIMULATION.includes(pkg) && match[2] === 'src' && /\bMath\.random\b|\bDate\.now\b|\bperformance\.now\b/.test(source)) {
      problems.push({ file, message: 'la simulación debe ser reproducible: usa Random y FixedClock' });
    }
  }
  return problems;
}
