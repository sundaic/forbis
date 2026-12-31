import type { Tone } from '#lib/labels.js';

/** The accent strip down the side of a card, matching its status badge. */
export const STRIPS: Record<Tone, string> = {
	neutral: 'bg-input',
	info: 'bg-primary/60',
	warning: 'bg-gold',
	success: 'bg-primary',
	danger: 'bg-destructive'
};
