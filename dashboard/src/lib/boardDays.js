import { TIMEZONES, TIME_ZONE } from './timezone';

// Days and months of the board, as 'YYYY-MM-DD' and 'YYYY-MM' on the team's
// clock. Indonesia has no daylight saving, so a fixed offset is enough.
const { offset } = TIMEZONES.find((t) => t.value === TIME_ZONE);
const SUFFIX = `+0${offset}:00`;

/** The team's wall clock, in the shape of a datetime-local input. */
export const toLocal = (time) => new Date(new Date(time).getTime() + offset * 3600e3).toISOString().slice(0, 16);
export const fromLocal = (local) => `${local}:00${SUFFIX}`;

export const dayOf = (time) => toLocal(time).slice(0, 10);
export const clockOf = (time) => toLocal(time).slice(11);
export const today = () => dayOf(Date.now());

const utc = (day) => new Date(`${day}T00:00:00Z`);
const label = (day, options) => utc(day).toLocaleDateString('en-US', { ...options, timeZone: 'UTC' });
export const weekday = (day, size = 'short') => label(day, { weekday: size });
export const monthName = (month) => label(`${month}-01`, { month: 'long', year: 'numeric' });

export function shiftMonth(month, by) {
  const d = utc(`${month}-01`);
  d.setUTCMonth(d.getUTCMonth() + by);
  return d.toISOString().slice(0, 7);
}

export function daysOf(month) {
  const [y, m] = month.split('-').map(Number);
  const count = new Date(Date.UTC(y, m, 0)).getUTCDate();
  return Array.from({ length: count }, (_, i) => `${month}-${String(i + 1).padStart(2, '0')}`);
}

/** The query of every post from one day to another, both included. */
export const between = (from, to) => ({ start: `${from}T00:00:00${SUFFIX}`, end: `${to}T23:59:59${SUFFIX}` });

export const rangeOf = (month) => {
  const days = daysOf(month);
  return between(days[0], days[days.length - 1]);
};

export function shiftDay(day, by) {
  const d = utc(day);
  d.setUTCDate(d.getUTCDate() + by);
  return d.toISOString().slice(0, 10);
}

export function daysBetween(from, to) {
  const days = [];
  for (let d = from; d <= to; d = shiftDay(d, 1)) days.push(d);
  return days;
}

export const shortDay = (day) => label(day, { day: 'numeric', month: 'short' });

/** The week of columns on screen: from the picked day, always seven full days. */
export function visibleDays(days, day) {
  const from = Math.min(Math.max(days.indexOf(day), 0), days.length - 7);
  return days.slice(from, from + 7);
}
