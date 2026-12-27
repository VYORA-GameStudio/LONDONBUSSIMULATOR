import { CanvasTexture, SRGBColorSpace } from 'three';

/** Rótulos de destino, por el nombre de su material en el modelo. */
export type Blinds = Readonly<Record<'blind_front' | 'blind_side' | 'blind_rear', CanvasTexture>>;

const LETTER = '"Barlow Semi Condensed", "Arial Narrow", sans-serif';
const INK = '#f6f3e6';

function board(width: number, height: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const canvas = Object.assign(document.createElement('canvas'), { width, height });
  const g = canvas.getContext('2d')!;
  g.fillStyle = '#07080a';
  g.fillRect(0, 0, width, height);
  g.fillStyle = INK;
  g.textBaseline = 'alphabetic';
  return [canvas, g];
}

/** Escribe el texto lo más grande que quepa. */
function fit(g: CanvasRenderingContext2D, text: string, x: number, y: number, width: number, size: number, align: CanvasTextAlign = 'left'): void {
  g.textAlign = align;
  do g.font = `700 ${size}px ${LETTER}`;
  while (g.measureText(text).width > width && (size -= 4) > 20);
  g.fillText(text, x, y + size * 0.35);
}

export const texture = (canvas: HTMLCanvasElement): CanvasTexture => Object.assign(new CanvasTexture(canvas), { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 4 });

/** Rótulos dibujados con letra libre. Sin línea, fuera de servicio. */
export function drawBlinds(service: { readonly line: string; readonly to: string } | null): Blinds {
  const to = service ? service.to.split(' / ')[0]! : 'Out of Service';
  const [front, f] = board(1024, 212);
  if (service) {
    fit(f, to, 56, 106, 660, 128);
    fit(f, service.line, 976, 106, 230, 178, 'right');
  } else fit(f, to, 512, 106, 860, 138, 'center');
  const [side, s] = board(768, 210);
  if (service) {
    fit(s, service.line, 36, 105, 190, 150);
    fit(s, to, 250, 105, 490, 92);
  } else fit(s, to, 384, 105, 680, 112, 'center');
  const [rear, r] = board(256, 256);
  if (service) fit(r, service.line, 128, 128, 226, 170, 'center');
  else fit(r, 'Sorry', 128, 128, 200, 76, 'center');
  return { blind_front: texture(front), blind_side: texture(side), blind_rear: texture(rear) };
}
