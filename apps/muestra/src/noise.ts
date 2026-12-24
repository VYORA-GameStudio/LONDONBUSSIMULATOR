/** Ruido fractal suave en 0..1, reproducible con la semilla. */
export function createRandom(seed: number): (x: number, y: number, z: number, octaves: number) => number {
  const hash = (x: number, y: number, z: number): number => {
    let h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1274126177) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
  };
  const smooth = (t: number): number => t * t * (3 - 2 * t);
  const value = (x: number, y: number, z: number): number => {
    const [i, j] = [Math.floor(x), Math.floor(y)];
    const [u, v] = [smooth(x - i), smooth(y - j)];
    const top = hash(i, j, z) * (1 - u) + hash(i + 1, j, z) * u;
    const low = hash(i, j + 1, z) * (1 - u) + hash(i + 1, j + 1, z) * u;
    return top * (1 - v) + low * v;
  };
  return (x, y, z, octaves) => {
    let [sum, amplitude, total] = [0, 1, 0];
    for (let o = 0; o < octaves; o++) {
      sum += value(x, y, z + o) * amplitude;
      total += amplitude;
      amplitude *= 0.52;
      const t = x * 1.62 - y * 1.18;
      y = x * 1.18 + y * 1.62;
      x = t;
    }
    return sum / total;
  };
}
