import { readFile, readdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { promisify } from 'node:util';
import { gzip } from 'node:zlib';
import { type Plugin, defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

/** Deja junto a cada modelo su copia en gzip: el alojamiento no comprime los GLB y así pesan la mitad (`src/load.ts`). */
const packModels = (): Plugin => {
  let dir = '';
  return {
    name: 'modelos-gzip',
    configResolved: ({ root, build }) => void (dir = resolve(root, build.outDir, 'assets')),
    async closeBundle() {
      const pack = promisify(gzip);
      await Promise.all((await readdir(dir)).filter((f) => f.endsWith('.glb')).map(async (f) => writeFile(resolve(dir, f.replace(/glb$/, 'glz')), await pack(await readFile(resolve(dir, f)), { level: 9 }))));
    },
  };
};

/** El icono va dibujado dentro de la página, para que salga con la primera pintura; en la web, además, como icono y manifiesto. */
const brand = (web: boolean): Plugin => ({
  name: 'icono',
  transformIndexHtml: async (html) => {
    let copy = 0;
    const svg = await readFile(resolve(import.meta.dirname, 'public/icono.svg'), 'utf8');
    return {
      // dos dibujos en la misma página no pueden compartir nombres de degradados
      html: html.replace(/<!--icono-->/g, () => svg.replace(/id="(\w+)"/g, `id="$1${++copy}"`).replace(/url\(#(\w+)\)/g, `url(#$1${copy})`)),
      tags: web ? [
        { tag: 'link', attrs: { rel: 'icon', type: 'image/svg+xml', href: './icono.svg' } },
        { tag: 'link', attrs: { rel: 'apple-touch-icon', href: './icono-180.png' } },
        { tag: 'link', attrs: { rel: 'manifest', href: './manifest.webmanifest' } },
      ] : [],
    };
  },
});

// Por defecto, un único HTML que se abre con doble clic. Con `--mode web`, ficheros separados para servirlos por HTTP.
export default defineConfig(({ mode }) => ({
  publicDir: mode === 'web' ? 'public' : false,
  plugins: mode === 'web' ? [brand(true), packModels()] : [brand(false), viteSingleFile()],
  build: { target: 'es2022', outDir: mode === 'web' ? 'dist-web' : 'dist', emptyOutDir: true, chunkSizeWarningLimit: 4000 },
}));
