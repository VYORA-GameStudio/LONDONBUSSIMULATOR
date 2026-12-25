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
  { name: 'Parada y muro', x: 146.7, y: null, z: 246.8, to: [150, 8, 200], fov: 55 },
  { name: 'Calzada hacia el norte', x: 159.2, y: null, z: 296, to: [160.5, 9, 190], fov: 52 },
  { name: 'Acera este', x: 174.4, y: null, z: 214, to: [141, 14, 262], fov: 60 },
  { name: 'Hacia Parliament Square', x: 147.5, y: null, z: 322, to: [262, 41, 359], fov: 60 },
  { name: 'Detalle de capiteles', x: 146, y: 21, z: 262, to: [134.5, 22.6, 257], fov: 40 },
  { name: 'A vista de pájaro', x: 170, y: 38, z: 344, to: [141, 12, 250], fov: 55 },
];
