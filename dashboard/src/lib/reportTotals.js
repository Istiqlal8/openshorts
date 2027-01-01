export const KINDS = [['published', 'Published'], ['scheduled', 'Scheduled'], ['failed', 'Failed']];

/** {published, scheduled, failed} of some count rows. */
export const totals = (counts) => counts.reduce(
  (t, c) => ({ ...t, [c.kind]: t[c.kind] + c.n }), { published: 0, scheduled: 0, failed: 0 });

export const perDay = (counts, kind, days) => days.map((day) => ({
  day, n: counts.filter((c) => c.day === day && c.kind === kind).reduce((n, c) => n + c.n, 0),
}));

/** The accounts with their totals, the busiest first. */
export const perAccount = (data) => data.accounts
  .map((a) => ({ ...a, ...totals(data.counts.filter((c) => c.account === a.id)) }))
  .sort((a, b) => b.published - a.published || b.failed - a.failed || a.name.localeCompare(b.name));

export function perReason(failures) {
  const sum = {};
  failures.forEach((f) => { sum[f.reason] = (sum[f.reason] || 0) + f.n; });
  return Object.entries(sum).map(([reason, n]) => ({ reason, n })).sort((a, b) => b.n - a.n);
}

export const count = (n) => (n == null ? '–' : n.toLocaleString('en-US'));
