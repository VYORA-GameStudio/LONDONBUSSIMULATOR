type FullscreenRoot = HTMLElement & { webkitRequestFullscreen?: () => Promise<void> | void };
const root = document.documentElement as FullscreenRoot;

/** Abierto desde el icono de la pantalla de inicio. */
export const standalone = (): boolean => (matchMedia('(display-mode: fullscreen)').matches && !document.fullscreenElement) || matchMedia('(display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true;
export const canFill = (): boolean => Boolean(root.requestFullscreen ?? root.webkitRequestFullscreen);
export const filled = (): boolean => Boolean(document.fullscreenElement) || standalone();

/** Pantalla completa y giro a horizontal. Safari de iPhone puede no permitirlo: entonces manda el giro del usuario. */
export async function fill(): Promise<void> {
  if (standalone()) return;
  try {
    await (root.requestFullscreen ? root.requestFullscreen({ navigationUI: 'hide' }) : root.webkitRequestFullscreen?.());
    await (screen.orientation as ScreenOrientation & { lock?: (to: string) => Promise<void> }).lock?.('landscape');
  } catch {
    // sin permiso o sin soporte: se juega igual, en horizontal y con la barra del navegador
  }
}
