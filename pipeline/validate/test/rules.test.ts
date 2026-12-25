import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { type TestContext, test } from 'node:test';
import { checkArchitecture, checkBudgets, checkLicenses } from '../rules.ts';

function repo(t: TestContext, content: Record<string, string | Buffer>): { root: string; files: string[] } {
  const root = mkdtempSync(join(tmpdir(), 'lbs-'));
  t.after(() => rmSync(root, { recursive: true }));
  for (const [file, data] of Object.entries(content)) {
    mkdirSync(dirname(join(root, file)), { recursive: true });
    writeFileSync(join(root, file), data);
  }
  return { root, files: Object.keys(content) };
}

const card = (license: string, extra: object = {}): string =>
  JSON.stringify({ title: 'Banco', author: 'Equipo', source: 'https://example.org/banco', license, checkedOn: '2026-12-01', ...extra });

function glb(triangles: number, nodes: string[], extra: object = {}): Buffer {
  let json = JSON.stringify({
    asset: { version: '2.0' },
    accessors: [{ count: triangles * 3 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
    nodes: nodes.map((name) => ({ name, mesh: 0 })),
    ...extra,
  });
  json = json.padEnd(Math.ceil(json.length / 4) * 4);
  const head = Buffer.alloc(20);
  [0x46546c67, 2, 20 + json.length, json.length, 0x4e4f534a].forEach((v, i) => head.writeUInt32LE(v, i * 4));
  return Buffer.concat([head, Buffer.from(json)]);
}

test('rechaza un activo sin licencia, con licencia prohibida o con ficha incompleta', (t) => {
  const { root, files } = repo(t, {
    'a/sin.glb': glb(1, ['x']),
    'a/nd.png': '',
    'a/nd.png.license.json': card('CC-BY-ND-4.0'),
    'a/rota.png': '',
    'a/rota.png.license.json': '{"license":"CC0-1.0"}',
    'a/bien.png': '',
    'a/bien.png.license.json': card('CC0-1.0'),
  });
  const found = checkLicenses(root, files);
  assert.ok(found.some((p) => p.file === 'a/sin.glb'));
  assert.ok(found.some((p) => p.message.includes('CC-BY-ND-4.0')));
  assert.equal(found.filter((p) => p.file.startsWith('a/rota')).length, 4);
  assert.ok(!found.some((p) => p.file.startsWith('a/bien')));
});

test('rechaza un activo demasiado pesado y cuenta mallas repetidas', (t) => {
  const { root, files } = repo(t, {
    'props/grande.glb': glb(600, ['a', 'b']),
    'props/bien.glb': glb(400, ['a', 'b']),
    'otra/suelto.glb': glb(1, ['a']),
    'props/enorme.dat': Buffer.alloc(11 * 1024 ** 2),
  });
  const found = checkBudgets(root, files, [{ prefix: 'props/', maxTriangles: 1000, maxMB: 1 }]);
  assert.deepEqual(found.map((p) => p.file).sort(), ['otra/suelto.glb', 'props/enorme.dat', 'props/grande.glb']);
});

test('rechaza un vehículo al que le falta una pieza', (t) => {
  const { root, files } = repo(t, { 'bus/x.glb': glb(1, ['wheel_FL']) });
  const found = checkBudgets(root, files, [{ prefix: 'bus/', maxTriangles: 10, maxMB: 1, requiredNodes: ['wheel_FL', 'wheel_FR'] }]);
  assert.deepEqual(found.map((p) => p.message), ['falta la pieza «wheel_FR»']);
});

test('rechaza dependencias prohibidas y simulación no reproducible', (t) => {
  const { root, files } = repo(t, {
    'packages/traffic/src/a.ts': "import { Mesh } from 'three';\n",
    'packages/traffic/src/b.ts': "import { x } from '#ui';\n",
    'packages/traffic/src/c.ts': 'export const r = Math.random();\n',
    'packages/traffic/src/d.ts': "import { y } from '../../core/src/index.ts';\n",
    'packages/traffic/src/bien.ts': "import { Random } from '#core';\nimport { z } from './bien2.ts';\n",
    'packages/traffic/src/bien2.ts': "// import 'three'\nconst o = { Date: 1 };\nexport const s = `import 'three' ${o.Date}${Math.sin(1)}`;\n",
    'packages/render/src/bien.ts': "import { Mesh } from 'three';\n",
    'packages/inventado/src/a.ts': '',
  });
  const found = checkArchitecture(root, files).map((p) => p.file);
  assert.deepEqual(found, ['a', 'b', 'c', 'd'].map((f) => `packages/traffic/src/${f}.ts`).concat('packages/inventado/src/a.ts'));
});

test('no se deja esquivar', (t) => {
  const evasions: Record<string, string> = {
    'packages/traffic/src/plantilla.ts': 'import(`three`);',
    'packages/traffic/src/variable.ts': "const x = 'three'; import(x);",
    'packages/traffic/src/comentario.ts': "import /*x*/ 'three';",
    'packages/traffic/src/reexporta.ts': "export * from 'three/webgpu';",
    'packages/traffic/src/require.ts': "import { createRequire } from 'node:module'; createRequire('x')('three');",
    'packages/traffic/src/parecido.ts': "import 'three-stdlib';",
    'packages/traffic/src/vista.tsx': "import 'three'; export const v = <a/>;",
    'packages/traffic/src/antiguo.js': "import 'three';",
    'packages/traffic/index.ts': "import 'three';",
    'packages/traffic/src/fecha.ts': 'export const d = new Date();',
    'packages/traffic/src/corchetes.ts': "export const r = Math['random']();",
    'packages/traffic/src/alias.ts': 'const m = Math; export const r = m.random();',
    'packages/traffic/src/roto.ts': 'const = ;',
    'apps/game/largo.ts': '\n'.repeat(600),
  };
  const { root, files } = repo(t, evasions);
  assert.deepEqual([...new Set(checkArchitecture(root, files).map((p) => p.file))].sort(), Object.keys(evasions).sort());
});

test('rechaza formatos sin ficha, fichas falsas y GLB engañosos', (t) => {
  const bad: Record<string, string | Buffer> = {};
  for (const ext of ['gif', 'avif', 'zip', 'usdz', 'stl', 'gpkg', 'aac', 'formato-futuro']) bad[`a/x.${ext}`] = '';
  const cards: [string, object][] = [['autor', { author: 'desconocido' }], ['origen', { source: 'n/a' }], ['ajeno', { source: 'propio' }], ['futuro', { checkedOn: '2099-01-01' }], ['imposible', { checkedOn: '2026-02-30' }]];
  for (const [name, extra] of cards) bad[`a/${name}.png.license.json`] = card('CC0-1.0', extra);
  const { root, files } = repo(t, { ...bad, ...Object.fromEntries(cards.map(([name]) => [`a/${name}.png`, ''])) });
  assert.deepEqual([...new Set(checkLicenses(root, files).map((p) => p.file))].sort(), Object.keys(bad).sort());

  const budget = [{ prefix: 'props/', maxTriangles: 1000, maxMB: 1 }];
  const instances = { nodes: [{ mesh: 0, extensions: { EXT_mesh_gpu_instancing: { attributes: { TRANSLATION: 1 } } } }], accessors: [{ count: 300 }, { count: 50 }] };
  const models = repo(t, {
    'props/instancias.glb': glb(1, ['a'], instances),
    'props/accesor.glb': glb(1, ['a'], { accessors: [] }),
    'props/externo.glb': glb(1, ['a'], { images: [{ uri: 'x.png' }] }),
    'props/materiales.glb': glb(1, ['a'], { materials: Array(400).fill({}) }),
    'props/suelto.gltf': '{}',
    'props/bien.glb': glb(1, ['a']),
  });
  assert.deepEqual(checkBudgets(models.root, models.files, budget).map((p) => p.file).sort(), models.files.filter((f) => !f.includes('bien')).sort());
});
