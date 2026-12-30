// How the check tabs write costs and times.

/** Small costs need more than cents: $0.0042. */
export function dollars(value: number): string {
  return `$${value.toFixed(value !== 0 && value < 1 ? 4 : 2)}`
}

export function seconds(value: number): string {
  return value < 60 ? `${value.toFixed(1)}\u00a0s` : `${Math.floor(value / 60)}\u00a0min ${Math.round(value % 60)}\u00a0s`
}
