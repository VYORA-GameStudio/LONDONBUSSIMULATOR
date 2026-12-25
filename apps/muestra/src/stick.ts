/** Palanca táctil: de píxeles a un vector de −1 a 1, con zona muerta y sin pasar del borde. */
export function stickVector(dx: number, dy: number, radius: number, dead = 0.14): [number, number] {
  const reach = Math.hypot(dx, dy) / radius;
  if (reach <= dead) return [0, 0];
  const push = Math.min(1, (reach - dead) / (1 - dead)) / reach / radius;
  return [dx * push, dy * push];
}
