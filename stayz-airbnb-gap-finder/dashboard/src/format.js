export const aud = (n) =>
  n == null ? '—' : new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 }).format(n)

export const audc = (n) =>
  n == null ? '—' : new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 2 }).format(n)

export const pct = (n) => (n == null ? '—' : `${n > 0 ? '+' : ''}${n}%`)

export const scoreClass = (s) => (s >= 75 ? 'hi' : s >= 45 ? 'mid' : 'lo')
