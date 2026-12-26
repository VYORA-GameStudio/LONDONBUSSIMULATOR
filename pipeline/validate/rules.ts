import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { join, posix } from 'node:path';
import { parseAst } from 'rolldown/parseAst';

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

/** Código y texto del proyecto. Todo lo demás se considera activo o dato y necesita ficha. */
const NOT_ASSET = /\.(ts|mjs|js|py|sh|ps1|html|css|json|md|txt|yml|yaml|toml|webmanifest)$|(^|\/)(\.gitignore|\.nvmrc|\.gitattributes|LICENSE)$/i;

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
  for (const file of files.filter((f) => !NOT_ASSET.test(f))) {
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
    if (REQUIRED.some((key) => typeof data[key] !== 'string')) continue;
    const checked = String(data['checkedOn']);
    const date = new Date(`${checked}T00:00:00Z`);
    // Un día de margen: la fecha local puede ir por delante de UTC.
    if (Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== checked || date.getTime() > Date.now() + 864e5) {
      problems.push({ file: card, message: 'checkedOn debe ser una fecha AAAA-MM-DD real y no futura' });
    }
    if (/^(desconocid[oa]|unknown|anonymous|an[oó]nimo|n\/?a|-|\?)$/i.test(String(data['author']).trim())) {
      problems.push({ file: card, message: 'autor desconocido: sin autor no hay licencia verificable' });
    }
    const own = data['license'] === 'LicenseRef-LBS-Original';
    if (!/^https:\/\/\S+\.\S+/.test(String(data['source'])) && !(own && data['source'] === 'propio')) {
      problems.push({ file: card, message: 'source debe ser un enlace https, o «propio» en obra original' });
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
  /** Solo si no es el general: las versiones lejanas reúnen toda la zona. */
  readonly maxMaterials?: number;
  readonly requiredNodes?: readonly string[];
}

export const MAX_MATERIALS = 24;

interface Gltf {
  accessors?: { count: number }[];
  meshes?: { primitives: { mode?: number; indices?: number; attributes: Record<string, number> }[] }[];
  nodes?: { name?: string; mesh?: number; extensions?: Record<string, { attributes?: Record<string, number> }> }[];
  materials?: unknown[];
  images?: { uri?: string }[];
  buffers?: { uri?: string }[];
}

export function glbStats(buffer: Buffer): { triangles: number; nodes: string[]; materials: number } {
  if (buffer.length < 20 || buffer.readUInt32LE(0) !== 0x46546c67) throw new Error('no es un GLB');
  if (buffer.readUInt32LE(16) !== 0x4e4f534a) throw new Error('GLB sin bloque JSON');
  const json = JSON.parse(buffer.toString('utf8', 20, 20 + buffer.readUInt32LE(12))) as Gltf;
  if ([...(json.images ?? []), ...(json.buffers ?? [])].some((x) => x.uri)) throw new Error('depende de ficheros externos');
  const size = (accessor: number | undefined): number => {
    const count = json.accessors?.[accessor ?? -1]?.count;
    if (count === undefined) throw new Error('accesor inexistente');
    return count;
  };
  const perMesh = (json.meshes ?? []).map((mesh) =>
    mesh.primitives.reduce((sum, p) => {
      const count = size(p.indices ?? p.attributes['POSITION']);
      const mode = p.mode ?? 4;
      return sum + (mode === 4 ? count / 3 : mode === 5 || mode === 6 ? Math.max(0, count - 2) : 0);
    }, 0),
  );
  const nodes = json.nodes ?? [];
  // Por nodo e instancia: una malla repetida cuesta lo mismo cada vez que se dibuja.
  const triangles = nodes.reduce((sum, n) => {
    if (n.mesh === undefined) return sum;
    const instances = n.extensions?.['EXT_mesh_gpu_instancing']?.attributes;
    return sum + (perMesh[n.mesh] ?? 0) * (instances ? size(Object.values(instances)[0]) : 1);
  }, 0);
  return { triangles, nodes: nodes.flatMap((n) => (n.name ? [n.name] : [])), materials: json.materials?.length ?? 0 };
}

export function checkBudgets(root: string, files: readonly string[], budgets: readonly AssetBudget[]): Problem[] {
  const problems: Problem[] = [];
  for (const file of files) {
    const mb = statSync(join(root, file)).size / 1024 ** 2;
    if (mb > MAX_FILE_MB) problems.push({ file, message: `${mb.toFixed(1)} MB: supera el máximo de ${MAX_FILE_MB} MB por fichero` });
    if (/\.gltf$/i.test(file)) problems.push({ file, message: 'usa GLB: el .gltf no se puede medir entero' });
    if (!/\.glb$/i.test(file)) continue;
    const budget = budgets.filter((b) => file.startsWith(b.prefix)).sort((a, b) => b.prefix.length - a.prefix.length)[0];
    if (!budget) {
      problems.push({ file, message: 'GLB fuera de las carpetas con presupuesto (pipeline/validate/budgets.json)' });
      continue;
    }
    try {
      const stats = glbStats(readFileSync(join(root, file)));
      if (stats.triangles > budget.maxTriangles) problems.push({ file, message: `${stats.triangles} triángulos: máximo ${budget.maxTriangles}` });
      const materials = budget.maxMaterials ?? MAX_MATERIALS;
      if (stats.materials > materials) problems.push({ file, message: `${stats.materials} materiales: máximo ${materials}` });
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

/** Sin Three.js, sin DOM y reproducible. `environment` calcula sol y clima; `render` los dibuja. */
const SIMULATION = ['roads', 'physics', 'vehicles', 'traffic', 'people', 'service', 'environment'];
const PRESENTATION = ['render', 'audio', 'ui', 'world'];
/** Los módulos de simulación que se necesitan mutuamente se comunican por contratos de `core`, no entre sí. */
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
  render: ['core', 'config', 'world', ...SIMULATION],
  audio: ['core', 'config', ...SIMULATION],
  ui: ['core', 'config', ...SIMULATION],
};
/** Paquetes externos admitidos por módulo; cualquier otro se rechaza hasta añadirlo aquí a propósito. */
const EXTERNAL: Readonly<Record<string, readonly string[]>> = Object.fromEntries(PRESENTATION.map((p) => [p, ['three']]));
const MAX_LINES = 500;

interface Node {
  readonly type: string;
  readonly [key: string]: unknown;
}

/** Recorre el árbol sintáctico: ni comentarios, ni comillas, ni alias esconden un import. */
function walk(node: unknown, visit: (n: Node, parent: Node | null) => void, parent: Node | null = null): void {
  if (Array.isArray(node)) {
    for (const child of node) walk(child, visit, parent);
  } else if (node && typeof node === 'object') {
    const n = node as Node;
    if (typeof n.type === 'string') visit(n, parent);
    for (const child of Object.values(n)) walk(child, visit, typeof n.type === 'string' ? n : parent);
  }
}

const NOT_REPRODUCIBLE = new Set(['Date', 'performance', 'crypto', 'setTimeout', 'setInterval', 'requestAnimationFrame', 'globalThis', 'window', 'document']);

export function analyse(source: string, tsx = false): { imports: (string | null)[]; impure: string[] } {
  const imports: (string | null)[] = [];
  const impure = new Set<string>();
  walk(parseAst(source, { lang: tsx ? 'tsx' : 'ts' }), (n, parent) => {
    const from = n['source'] as Node | null | undefined;
    if (/^(Import|ExportNamed|ExportAll)Declaration$/.test(n.type) && from) imports.push(String(from['value']));
    if (n.type === 'ImportExpression') imports.push(typeof from?.['value'] === 'string' ? from['value'] : null);
    if (n.type !== 'Identifier') return;
    const name = String(n['name']);
    if (name === 'require' || name === 'createRequire') imports.push(null);
    const isProperty = (parent?.type === 'MemberExpression' && parent['property'] === n && !parent['computed'])
      || (parent?.type === 'Property' && parent['key'] === n && !parent['shorthand']) || /^TS/.test(parent?.type ?? '');
    if (isProperty) return;
    if (NOT_REPRODUCIBLE.has(name)) impure.add(name);
    if (name === 'Math') {
      const direct = parent?.type === 'MemberExpression' && parent['object'] === n && !parent['computed'];
      const member = direct ? String((parent['property'] as Node)['name']) : '(alias)';
      if (!direct || member === 'random') impure.add(`Math.${member}`);
    }
  });
  return { imports, impure: [...impure] };
}

export function checkArchitecture(root: string, files: readonly string[]): Problem[] {
  const problems: Problem[] = [];
  for (const file of files) {
    if (!/^(packages|apps|pipeline)\//.test(file) || !/\.[cm]?[jt]sx?$/.test(file)) continue;
    const source = readFileSync(join(root, file), 'utf8');
    const lines = source.split('\n').length;
    if (lines > MAX_LINES) problems.push({ file, message: `${lines} líneas: máximo ${MAX_LINES}` });
    if (!file.startsWith('packages/')) continue;
    const match = /^packages\/([^/]+)\/(src|test)\/.+\.tsx?$/.exec(file);
    if (!match) {
      problems.push({ file, message: 'el código de un módulo va en TypeScript dentro de src/ o test/' });
      continue;
    }
    const pkg = match[1]!;
    const allowed = DEPENDENCIES[pkg];
    if (!allowed) {
      problems.push({ file, message: `módulo «${pkg}» sin dependencias declaradas en rules.ts` });
      continue;
    }
    let found: ReturnType<typeof analyse>;
    try {
      found = analyse(source, file.endsWith('x'));
    } catch (error) {
      problems.push({ file, message: `no se puede analizar: ${(error as Error).message.split('\n')[0]}` });
      continue;
    }
    for (const target of found.imports) {
      if (target === null) {
        problems.push({ file, message: 'import dinámico sin nombre literal, o require: no se puede comprobar' });
      } else if (target.startsWith('#')) {
        const other = target.slice(1).split('/')[0]!;
        if (other !== pkg && !allowed.includes(other)) problems.push({ file, message: `«${pkg}» no puede depender de «${other}»` });
      } else if (target.startsWith('.')) {
        if (!posix.join(file, '..', target).startsWith(`packages/${pkg}/`)) {
          problems.push({ file, message: `importa fuera de su módulo: usa «#nombre» en lugar de ${target}` });
        }
      } else if (!(match[2] === 'test' && target.startsWith('node:'))) {
        const name = target.split('/').slice(0, target.startsWith('@') ? 2 : 1).join('/');
        if (!EXTERNAL[pkg]?.includes(name)) problems.push({ file, message: `«${pkg}» no puede importar ${name === 'three' ? 'Three.js' : `«${name}»`}` });
      }
    }
    if ((SIMULATION.includes(pkg) || pkg === 'core') && match[2] === 'src' && found.impure.length) {
      problems.push({ file, message: `la simulación debe ser reproducible y sin navegador: sobra ${found.impure.join(', ')}` });
    }
  }
  return problems;
}
