import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// Por defecto, un único HTML que se abre con doble clic. Con `--mode web`, ficheros separados para servirlos por HTTP.
export default defineConfig(({ mode }) => ({
  publicDir: mode === 'web' ? 'public' : false,
  plugins: mode === 'web' ? [] : [viteSingleFile()],
  build: { target: 'es2022', outDir: mode === 'web' ? 'dist-web' : 'dist', emptyOutDir: true, chunkSizeWarningLimit: 4000 },
}));
