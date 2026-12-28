import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseSettings } from '../src/settings.ts';

test('ajustes: sin nada guardado, los normales', () => {
  assert.deepEqual(parseSettings(null, false), { quality: parseSettings('{}', false).quality, look: 1, stats: false, sound: 0.8, speech: 1 });
  assert.equal(parseSettings('{"sound":0,"speech":3}', false).sound, 0);
  assert.equal(parseSettings('{"sound":0,"speech":3}', false).speech, 1);
});

test('ajustes: en el móvil la calidad es siempre media', () => {
  assert.equal(parseSettings('{"quality":"high"}', true).quality, 'medium');
  assert.equal(parseSettings('{"quality":"high"}', false).quality, 'high');
});

test('ajustes: lo estropeado o fuera de rango no rompe nada', () => {
  for (const text of ['{', 'null', '3', '{"look":"x","stats":"sí","quality":7}', '{"look":99}']) {
    const s = parseSettings(text, false);
    assert.equal(s.look, 1);
    assert.equal(s.stats, false);
  }
  assert.equal(parseSettings('{"look":1.5}', false).look, 1.5);
});
