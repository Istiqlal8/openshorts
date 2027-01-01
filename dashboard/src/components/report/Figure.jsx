import React from 'react';

/** A number with its name; a button when there is something to pick. */
export default function Figure({ label, value, onPick, picked }) {
  const Box = onPick ? 'button' : 'div';
  return (
    <Box onClick={onPick} aria-pressed={onPick ? picked : undefined}
      className={`card p-4 text-left ${picked ? 'border-brass' : ''}`}>
      <span className="block text-xs text-muted mb-1">{label}</span>
      <span className="block text-2xl text-ink font-semibold">{value}</span>
    </Box>
  );
}
