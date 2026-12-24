/** Diez vistas fijas para comparar siempre lo mismo. X este, Z sur; `y` nulo = a pie. */
export interface View {
  readonly name: string;
  readonly x: number;
  readonly y: number | null;
  readonly z: number;
  /** Punto al que mira. */
  readonly to: readonly [number, number, number];
  readonly fov: number;
}

export const VIEWS: readonly View[] = [
  { name: 'Esquina de la plaza', x: 163, y: null, z: 337, to: [133, 19, 283], fov: 58 },
  { name: 'Fachada completa', x: 171.6, y: null, z: 296, to: [140, 15.5, 262], fov: 66 },
  { name: 'Pórtico', x: 160, y: null, z: 262, to: [135, 17, 262], fov: 62 },
  { name: 'Portada', x: 147, y: null, z: 274.5, to: [135.5, 9.2, 261.5], fov: 55 },
  { name: 'Parada y muro', x: 146.4, y: null, z: 251, to: [150, 8, 200], fov: 55 },
  { name: 'Calzada hacia el norte', x: 159.2, y: null, z: 296, to: [160.5, 9, 190], fov: 52 },
  { name: 'Acera este', x: 174.4, y: null, z: 214, to: [141, 14, 262], fov: 60 },
  { name: 'Hacia Parliament Square', x: 149, y: null, z: 176, to: [152, 12, 290], fov: 55 },
  { name: 'Detalle de capiteles', x: 146, y: 21, z: 262, to: [134.5, 22.6, 257], fov: 40 },
  { name: 'A vista de pájaro', x: 196, y: 44, z: 318, to: [140, 9, 236], fov: 50 },
];
