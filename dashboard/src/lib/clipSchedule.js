/** Value of the "clips per day" choice that puts every clip on the first day. */
export const ALL_IN_ONE_DAY = 0;

const pad = (n) => String(n).padStart(2, '0');

/**
 * When each clip goes out, in wall-clock time of the chosen timezone.
 * Clips on the same day are `gapMinutes` apart; a day that runs past midnight
 * simply continues into the next one.
 */
export function buildSchedule(clips, { startOffset, time, perDay, gapMinutes }) {
    const [hours, minutes] = (time || '00:00').split(':').map(Number);
    return (clips || []).map((clip, index) => {
        const day = perDay === ALL_IN_ONE_DAY ? 0 : Math.floor(index / perDay);
        const slot = perDay === ALL_IN_ONE_DAY ? index : index % perDay;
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
