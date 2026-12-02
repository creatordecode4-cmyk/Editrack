export type Word = {
  /** caption text (Hinglish) */
  t: string;
  /** start / end on the edited timeline, seconds */
  s: number;
  e: number;
  /** true = hard line break after this word (end of phrase) */
  br?: boolean;
};

export type CaptionGroup = {from: number; to: number; words: Word[]; i0: number};
