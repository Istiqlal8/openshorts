import React from 'react';
import MusicBrowser from './music/MusicBrowser';

// Music: find, play and save the TikTok tracks to post clips with.
export default function MusicTab() {
  return (
    <>
      <p className="eyebrow mb-1.5">MUSIC</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">music</h1>
      <div className="card p-4"><MusicBrowser start="trending" pageSize={20} /></div>
    </>
  );
}
