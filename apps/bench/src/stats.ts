export function percentile(values: readonly number[], p: number): number {
  if (!values.length) return Number.NaN;
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))]!;
}

/** FPS medios del 1 % de fotogramas más lentos. */
export function lowFps(frameMs: readonly number[]): number {
  const worst = [...frameMs].sort((a, b) => b - a).slice(0, Math.max(1, Math.floor(frameMs.length / 100)));
  return 1000 / (worst.reduce((a, b) => a + b, 0) / worst.length);
}
