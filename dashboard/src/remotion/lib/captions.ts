import type { CaptionWord } from "./types";

export interface CaptionBlock {
  words: CaptionWord[];
  startMs: number;
  endMs: number;
  text: string;
}

// Mirrors caption_motion.py: hold a line over a short pause, never let it
// overlap the next one, and (phrases) break after a sentence or a long pause.
const HOLD_MS = 350;
const PHRASE_PAUSE_MS = 600;

const endsPhrase = (word: CaptionWord, next: CaptionWord): boolean =>
  /[.?!…]$/.test(word.text) || next.startMs - word.endMs >= PHRASE_PAUSE_MS;

function closeGaps(blocks: CaptionBlock[]): CaptionBlock[] {
  return blocks.map((block, i) => {
    const next = blocks[i + 1];
    if (!next || next.startMs - block.endMs >= HOLD_MS) return block;
    const endMs = Math.max(block.words[block.words.length - 1].startMs, next.startMs);
    const last = { ...block.words[block.words.length - 1], endMs };
    return { ...block, endMs, words: [...block.words.slice(0, -1), last] };
  });
}

/**
 * Groups word-level captions into display blocks.
 * Same logic as OpenShorts' generate_srt: max chars per block, max duration per block.
 */
export function groupCaptionsIntoBlocks(
  captions: CaptionWord[],
  maxChars = 20,
  maxDurationMs = 2000,
  phrases = false
): CaptionBlock[] {
  const blocks: CaptionBlock[] = [];
  let currentWords: CaptionWord[] = [];
  let blockStartMs = 0;

  for (const word of captions) {
    if (currentWords.length === 0) {
      currentWords.push(word);
      blockStartMs = word.startMs;
      continue;
    }

    const currentTextLen = currentWords.reduce(
      (sum, w) => sum + w.text.length + 1,
      0
    );
    const duration = word.endMs - blockStartMs;

    if (
      currentTextLen + word.text.length > maxChars ||
      duration > maxDurationMs ||
      (phrases && endsPhrase(currentWords[currentWords.length - 1], word))
    ) {
      // Finalize current block
      const lastWord = currentWords[currentWords.length - 1];
      blocks.push({
        words: [...currentWords],
        startMs: blockStartMs,
        endMs: lastWord.endMs,
        text: currentWords.map((w) => w.text).join(" "),
      });

      currentWords = [word];
      blockStartMs = word.startMs;
    } else {
      currentWords.push(word);
    }
  }

  // Final block
  if (currentWords.length > 0) {
    const lastWord = currentWords[currentWords.length - 1];
    blocks.push({
      words: [...currentWords],
      startMs: blockStartMs,
      endMs: lastWord.endMs,
      text: currentWords.map((w) => w.text).join(" "),
    });
  }

  return closeGaps(blocks);
}

/**
 * Find the active word at a given time in milliseconds.
 */
export function getActiveWordIndex(
  words: CaptionWord[],
  timeMs: number
): number {
  for (let i = 0; i < words.length; i++) {
    if (timeMs >= words[i].startMs && timeMs < words[i].endMs) {
      return i;
    }
  }
  return -1;
}
