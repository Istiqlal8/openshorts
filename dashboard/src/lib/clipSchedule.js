/** Value of the "clips per day" choice that puts every clip on the first day. */
export const ALL_IN_ONE_DAY = 0;

const pad = (n) => String(n).padStart(2, '0');

/**
 * When each clip goes out, in wall-clock time of the chosen timezone.
 * Clips on the same day are `gapMinutes` apart; a day that runs past midnight
 * simply continues into the next one. Clips in `skip` take no slot.
 */
export function buildSchedule(clips, { startOffset, time, perDay, gapMinutes, skip = [] }) {
    const [hours, minutes] = (time || '00:00').split(':').map(Number);
    const waiting = (clips || []).map((clip, index) => ({ clip, index })).filter(({ index }) => !skip.includes(index));
    return waiting.map(({ clip, index }, n) => {
        const day = perDay === ALL_IN_ONE_DAY ? 0 : Math.floor(n / perDay);
        const slot = perDay === ALL_IN_ONE_DAY ? n : n % perDay;
        const date = new Date();
        date.setDate(date.getDate() + startOffset + day);
        date.setHours(hours, minutes + slot * gapMinutes, 0, 0);
        return { clip, index, date };
    });
}

export function clockTime(date) {
    return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** "2026-04-06T12:00:00": the API reads it in the timezone sent beside it. */
export function localDateTime(date) {
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${clockTime(date)}:00`;
}
