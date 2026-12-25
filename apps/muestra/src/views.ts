/** Vistas fijas para comparar siempre lo mismo; las diez primeras tienen tecla. X este, Z sur; `y` nulo = a pie. */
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
  { name: 'A vista de pájaro', x: 159, y: 46, z: 366, to: [158, 8, 262], fov: 55 },
  { name: 'Acera este, tramo norte', x: 156, y: null, z: 208, to: [182, 13, 187], fov: 64 },
  { name: 'Whitehall Club, en Derby Gate', x: 157, y: null, z: 214, to: [181, 14.5, 238], fov: 64 },
  { name: 'Casas georgianas, 43 y 44', x: 154, y: null, z: 266, to: [179, 13, 258], fov: 62 },
  { name: 'Esquina de Bridge Street', x: 157, y: null, z: 333, to: [180, 21.5, 304], fov: 66 },
  { name: 'Foreign Office', x: 169, y: null, z: 186, to: [141, 18, 153], fov: 68 },
  { name: 'Arco de King Charles Street', x: 153, y: null, z: 203, to: [130, 7.5, 201], fov: 60 },
  { name: 'Cabinet Office', x: 156, y: null, z: 62, to: [130, 15, 32], fov: 66 },
  { name: 'Richmond House', x: 183, y: null, z: 147, to: [203, 12.5, 139], fov: 70 },
  { name: 'Ministerio de Defensa', x: 160, y: null, z: 30, to: [203, 17, -8], fov: 72 },
  { name: 'Cenotafio', x: 154.6, y: null, z: 153, to: [161.3, 9.2, 143], fov: 62 },
  { name: 'Mujeres de la II Guerra Mundial', x: 147.2, y: null, z: 50.5, to: [154, 7.6, 44.2], fov: 60 },
  { name: 'Conde Haig', x: 139.8, y: null, z: -28, to: [146, 7.8, -36], fov: 58 },
  { name: 'Mariscales de Raleigh Green', x: 169.5, y: null, z: 33, to: [180, 7.6, 43], fov: 58 },
  { name: 'Banqueting House', x: 133, y: null, z: -42, to: [157, 14, -64], fov: 68 },
  { name: 'Órdenes de Banqueting House', x: 144.5, y: 13, z: -78, to: [155, 14.8, -72], fov: 62 },
  { name: 'Horse Guards', x: 137, y: null, z: -103.7, to: [92, 13.5, -93.3], fov: 62 },
  { name: 'Patio de Horse Guards', x: 107, y: null, z: -96.8, to: [84, 15, -91.4], fov: 72 },
  { name: 'Whitehall norte a vista de pájaro', x: 141, y: 36, z: -106, to: [92, 10, -90], fov: 58 },
  { name: 'Westminster Hall y New Palace Yard', x: 205, y: null, z: 356, to: [232, 21, 414], fov: 64 },
  { name: 'Patio de New Palace Yard', x: 224, y: null, z: 392, to: [262, 20, 408], fov: 72 },
  { name: 'Westminster Hall y St Stephen’s', x: 166, y: null, z: 428, to: [206, 21, 476], fov: 74 },
  { name: 'St Stephen’s y Victoria Tower', x: 170, y: null, z: 437, to: [217, 50, 612], fov: 44 },
  { name: 'Palacio de Westminster a vista de pájaro', x: 120, y: 92, z: 352, to: [252, 22, 500], fov: 56 },
  { name: 'Abadía de Westminster, portada norte', x: 66, y: null, z: 430, to: [82, 26, 480], fov: 66 },
  { name: 'Abadía y St Margaret’s', x: 172, y: null, z: 428, to: [112, 22, 474], fov: 66 },
  { name: 'Capilla de Enrique VII', x: 178, y: null, z: 486, to: [146, 19, 509], fov: 72 },
  { name: 'Torres occidentales', x: -52, y: null, z: 462, to: [12, 32, 504], fov: 66 },
  { name: 'Abadía a vista de pájaro', x: 156, y: 74, z: 398, to: [76, 20, 498], fov: 56 },
  { name: 'Torre de St Margaret’s', x: 84, y: null, z: 420, to: [108, 22, 444], fov: 66 },
  { name: 'Great George Street', x: 92, y: null, z: 322, to: [38, 22, 299], fov: 70 },
  { name: 'Great George Street hacia la plaza', x: -50, y: null, z: 312, to: [40, 30, 300], fov: 62 },
  { name: 'Government Offices, frente al parque', x: -112, y: null, z: 268, to: [-74, 16, 246], fov: 72 },
  { name: 'Government Offices a vista de pájaro', x: -70, y: 95, z: 372, to: [45, 14, 250], fov: 56 },
  { name: 'Puente de Westminster desde el Embankment', x: 331, y: null, z: 256, to: [450, 7, 338], fov: 66 },
  { name: 'Sobre el puente, hacia el Parlamento', x: 452, y: null, z: 345, to: [290, 42, 392], fov: 60 },
  { name: 'El Parlamento desde la otra orilla', x: 612, y: null, z: 408, to: [322, 34, 470], fov: 62 },
  { name: 'Victoria Embankment', x: 339, y: null, z: 70, to: [345, 9, 330], fov: 62 },
  { name: 'Horse Guards Parade', x: -20, y: null, z: -60, to: [104, 16, -92], fov: 62 },
  { name: 'St James’s Park y el lago', x: -96, y: null, z: 60, to: [-130, 3, 150], fov: 68 },
  { name: 'Foreign Office desde el parque', x: -112, y: null, z: 120, to: [-52, 22, 140], fov: 66 },
  { name: 'Parliament Square', x: 84, y: null, z: 402, to: [200, 34, 356], fov: 68 },
  { name: 'Old Palace Yard', x: 176, y: null, z: 520, to: [214, 40, 610], fov: 62 },
  { name: 'La zona entera a vista de pájaro', x: 420, y: 230, z: 600, to: [185, 0, 300], fov: 50 },
];
