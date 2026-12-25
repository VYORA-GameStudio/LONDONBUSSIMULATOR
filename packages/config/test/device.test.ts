import assert from 'node:assert/strict';
import { test } from 'node:test';
import { allowedQuality, isMobile, ResolutionGovernor } from '#config';

test('el móvil solo admite calidad media; el PC, las tres', () => {
  for (const asked of ['low', 'medium', 'high', 'otra', null]) assert.equal(allowedQuality(true, asked), 'medium');
  assert.deepEqual(['low', 'medium', 'high', 'otra', null].map((q) => allowedQuality(false, q)), ['low', 'medium', 'high', 'medium', 'medium']);
});

test('un portátil táctil con ratón sigue siendo un PC', () => {
  assert.equal(isMobile({ coarse: true, hover: false }), true);
  assert.equal(isMobile({ coarse: true, hover: true }), false);
  assert.equal(isMobile({ coarse: false, hover: true }), false);
  assert.equal(isMobile({ coarse: false, hover: true, forced: '1' }), true);
  assert.equal(isMobile({ coarse: true, hover: false, forced: '0' }), false);
});

test('la resolución baja hasta que va fluido y no oscila', () => {
  const g = new ResolutionGovernor();
  const fps = (): number => Math.min(60, 40 / g.scale ** 2); // limitado por la gráfica
  let changes = 0;
  for (let i = 0; i < 200; i++) if (g.measure(fps())) changes++;
  assert.ok(fps() >= 52 && g.scale < 1, `${g.scale}`);
  assert.ok(changes <= 5, `${changes} cambios`);
});

test('si bajar la resolución no ayuda, la devuelve y deja de probar', () => {
  const g = new ResolutionGovernor();
  let changes = 0;
  for (let i = 0; i < 100; i++) if (g.measure(30)) changes++; // ahorro de batería: 30 FPS fijos
  assert.equal(g.scale, 1);
  assert.equal(changes, 2);
});

test('un tirón suelto no cambia la resolución, y las rachas no la hacen oscilar sin fin', () => {
  const calm = new ResolutionGovernor();
  for (let i = 0; i < 60; i++) assert.equal(calm.measure(i % 5 ? 60 : 30), false);
  const g = new ResolutionGovernor();
  let changes = 0;
  for (let i = 0; i < 600; i++) if (g.measure(i % 20 < 10 ? 35 : 60)) changes++; // vistas pesadas y ligeras que no dependen de la resolución
  assert.ok(changes <= 14, `${changes} cambios`);
});

test('nunca sale de sus límites', () => {
  const g = new ResolutionGovernor();
  for (let f = 5; f < 50; f += 5) g.measure(f);
  assert.ok(g.scale >= 0.55 && g.scale <= 1);
});
