import { TIME_ZONE, zoneLabel } from './timezone';

export const formatPostTime = (iso) => (iso ? `${new Date(iso).toLocaleString(undefined, {
  weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: TIME_ZONE,
})} ${zoneLabel()}` : '');
