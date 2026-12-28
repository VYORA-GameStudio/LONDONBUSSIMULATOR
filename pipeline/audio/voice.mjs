/**
 * Avisos hablados: voz sintética británica (Kokoro-82M, Apache 2.0) generada aquí una sola vez. No son las grabaciones de TfL.
 *
 *   npm i --ignore-scripts kokoro-q8-shards@1.0.0 kokoro-js@1.2.1 phonemizer onnxruntime-node   # en una carpeta aparte
 *   cat node_modules/kokoro-q8-shards/*.bin > m.onnx     # y vocab.json: «vocab» de config.json de kokoro-onnx
 *   node pipeline/audio/voice.mjs <esa carpeta>
 *
 * Escribe assets-src/service/voz-<línea>.bin (varios MP3 seguidos) y voz.json (dónde empieza cada uno).
 */
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';

const home = resolve(process.argv[2]);
const need = createRequire(join(home, 'x.js'));
const ort = need('onnxruntime-node');
const { phonemize } = need('phonemizer');
const out = new URL('../../assets-src/service/', import.meta.url).pathname;
const VOICE = 'bf_emma';
const RATE = 24000;

const vocab = JSON.parse(readFileSync(join(home, 'vocab.json'), 'utf8'));
const style = readFileSync(join(home, `node_modules/kokoro-js/voices/${VOICE}.bin`));
const styles = new Float32Array(style.buffer.slice(style.byteOffset, style.byteOffset + style.byteLength));
const session = await ort.InferenceSession.create(join(home, 'm.onnx'), { intraOpNumThreads: 2 });

const DIGITS = { 24: 'twenty four', 29: 'twenty nine', 139: 'one three nine', 17: 'seventeen' };
/** Cómo se lee lo que no se escribe como suena. */
const SAID = [[/ \/ /g, ', '], [/&/g, 'and'], [/\bHM\b/g, 'H M'], [/\bWAES\b/g, 'waze'], [/\bSt (?=[A-Z])/g, 'Saint '], [/\bLlanvanor\b/g, 'Lanvanner'], [/Holborn/g, 'Hoeburn'], [/Tufnell/g, 'Tuffnul'], [/Murray/g, 'Murry'], [/Goodge/g, 'Goodj']];
const say = (text) => SAID.reduce((t, [a, b]) => t.replace(a, b), text);

async function speak(text, speed = 0.92) {
  const parts = [];
  for (const phrase of text.split(/(?<=[,.])\s+/)) {
    const mark = /[,.]$/.exec(phrase)?.[0] ?? '';
    parts.push((await phonemize(phrase.replace(/[,.]$/, ''), 'en')).join(' ') + mark);
  }
  const ps = parts.join(' ').replace(/ʲ/g, 'j').replace(/r/g, 'ɹ').replace(/x/g, 'k').replace(/ɬ/g, 'l').replace(/ z(?=[;:,.!?¡¿—…"«»“” ]|$)/g, 'z').trim();
  const ids = [...ps].map((c) => vocab[c]).filter((i) => i !== undefined);
  const n = Math.min(ids.length, 509);
  const { waveform } = await session.run({
    input_ids: new ort.Tensor('int64', BigInt64Array.from([0, ...ids, 0], BigInt), [1, ids.length + 2]),
    style: new ort.Tensor('float32', styles.slice(n * 256, n * 256 + 256), [1, 256]),
    speed: new ort.Tensor('float32', Float32Array.of(speed), [1]),
  });
  return { ps, wave: waveform.data };
}

/** Recorta silencios, iguala el volumen y comprime. */
function pack(wave) {
  let [a, b] = [0, wave.length];
  while (a < b && Math.abs(wave[a]) < 0.004) a++;
  while (b > a && Math.abs(wave[b - 1]) < 0.004) b--;
  a = Math.max(0, a - RATE * 0.03), (b = Math.min(wave.length, b + RATE * 0.08));
  const cut = wave.slice(a, b);
  const loud = [...cut].map(Math.abs).sort((p, q) => q - p)[Math.floor(cut.length * 0.01)] || 1;
  const pcm = Buffer.alloc(cut.length * 2);
  cut.forEach((v, i) => pcm.writeInt16LE(Math.round(Math.max(-1, Math.min(1, (v / loud) * 0.62)) * 32767), i * 2));
  return { seconds: cut.length / RATE, mp3: execFileSync('ffmpeg', ['-v', 'error', '-f', 's16le', '-ar', String(RATE), '-ac', '1', '-i', '-', '-codec:a', 'libmp3lame', '-b:a', '40k', '-map_metadata', '-1', '-f', 'mp3', '-'], { input: pcm }) };
}

const { services } = JSON.parse(readFileSync(join(out, 'lines.json'), 'utf8'));
const index = {};
const COMMON = {
  siguiente: 'The next stop is.', final: 'This bus terminates here. Please take all your belongings with you.',
  puertas: 'Please stand clear of the doors.', agarrarse: 'Please hold on. The bus is about to move.',
};
const book = { comun: COMMON };
for (const { line, way, to, stops } of services) {
  const list = (book[line] ??= {});
  list[`hacia-${way}`] = `${DIGITS[line]} to, ${say(to)}.`;
  for (const { name } of stops) list[name] = `${say(name)}.`;
}
for (const [file, texts] of Object.entries(book)) {
  const chunks = [];
  let [at, time] = [0, 0];
  for (const [key, text] of Object.entries(texts)) {
    const { ps, wave } = await speak(text);
    const { mp3, seconds } = pack(wave);
    (index[file] ??= {})[key] = [at, mp3.length];
    at += mp3.length;
    time += seconds;
    chunks.push(mp3);
    if (process.argv.includes('--fonemas')) console.log(`${key}\t${ps}\t${seconds.toFixed(1)} s`);
  }
  writeFileSync(join(out, `voz-${file}.bin`), Buffer.concat(chunks));
  console.log(`${file}: ${chunks.length} avisos, ${time.toFixed(0)} s, ${(at / 1024).toFixed(0)} KB`);
}
writeFileSync(join(out, 'voz.json'), `${JSON.stringify(index)}\n`);
