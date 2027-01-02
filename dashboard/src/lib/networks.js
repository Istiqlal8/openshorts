// Everything a clip can be posted to. Zernio serves the first three; a Repliz
// profile is one account on any of them.
export const NETWORKS = {
  tiktok: 'TikTok', instagram: 'Instagram', youtube: 'YouTube', facebook: 'Facebook', threads: 'Threads',
  twitter: 'X', linkedin: 'LinkedIn', pinterest: 'Pinterest', shopee: 'Shopee',
};

const BASE = ['tiktok', 'instagram', 'youtube'];

export const isRepliz = (userId) => String(userId || '').startsWith('repliz:');

/** TikTok music only travels through Repliz. */
export const takesMusic = (userId, picked) => isRepliz(userId) && picked.includes('tiktok');

/** The platforms to offer: a Repliz profile has only its own. */
export function platformsFor(userId, connected) {
  return isRepliz(userId) && connected ? connected : BASE;
}

/** {tiktok: true, …} from the picked list, the shape the post forms keep. */
export const asPicked = (list) => Object.fromEntries(list.map((p) => [p, true]));
