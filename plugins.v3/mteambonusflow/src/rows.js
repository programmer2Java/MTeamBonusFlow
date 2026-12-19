const collator = new Intl.Collator('zh-CN', { numeric: true, sensitivity: 'base' })

export const formatNumber = (value, digits = 3) => value == null ? '—' :
  Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits })

export function sortedRows(rows, key, descending) {
  return [...rows].sort((a, b) => {
    const left = a[key]
    const right = b[key]
    if (left == null || right == null) return Number(left == null) - Number(right == null)
    const order = typeof left === 'number' && typeof right === 'number' ?
      left - right : collator.compare(left, right)
    return (descending ? -order : order) || collator.compare(a.id ?? a.hash, b.id ?? b.hash)
  })
}

export function groupedRows(rows, keysOf) {
  const groups = new Map()
  for (const row of rows) {
    for (const group of keysOf(row)) {
      if (!groups.has(group)) groups.set(group, [])
      groups.get(group).push({ ...row, group })
    }
  }
  return [...groups.values()].flat()
}

export function apiMessage(error, fallback) {
  const detail = error?.response?.data?.detail
  return typeof detail === 'string' ? detail : (error?.message || fallback)
}
