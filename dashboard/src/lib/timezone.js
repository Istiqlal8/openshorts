// The team works in Indonesia: these are the only zones offered and shown.
export const TIMEZONES = [
  { value: 'Asia/Jakarta', label: 'WIB', offset: 7 },
  { value: 'Asia/Makassar', label: 'WITA', offset: 8 },
  { value: 'Asia/Jayapura', label: 'WIT', offset: 9 },
];

function detect() {
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (TIMEZONES.some((t) => t.value === tz)) return tz;
  } catch { /* no Intl zone: WIB */ }
  return 'Asia/Jakarta';
}

export const TIME_ZONE = detect();
export const zoneLabel = (tz = TIME_ZONE) => TIMEZONES.find((t) => t.value === tz)?.label || tz;
