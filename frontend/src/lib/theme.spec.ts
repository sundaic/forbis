import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

// Read from disk: Vite would hand back an empty string for a stylesheet import under test.
const css = readFileSync(new URL('../routes/layout.css', import.meta.url), 'utf8');

function token(name: string): string {
	const match = css.match(new RegExp(`--${name}: (#[0-9a-f]{6});`));
	if (!match) throw new Error(`missing color token --${name}`);
	return match[1];
}

function luminance(hex: string): number {
	const [r, g, b] = [1, 3, 5].map((start) => {
		const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
		return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
	});
	return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
	const [light, dark] = [luminance(token(a)), luminance(token(b))].sort((x, y) => y - x);
	return (light + 0.05) / (dark + 0.05);
}

describe('theme contrast (WCAG 2.2 AA)', () => {
	it.each([
		['foreground', 'background'],
		['foreground', 'card'],
		['muted-foreground', 'background'],
		['muted-foreground', 'muted'],
		['primary-foreground', 'primary'],
		['primary', 'background'],
		['secondary-foreground', 'secondary'],
		['foreground', 'gold'],
		['warning-foreground', 'warning'],
		['destructive', 'background']
	])('text %s on %s is at least 4.5:1', (text, surface) => {
		expect(contrast(text, surface)).toBeGreaterThanOrEqual(4.5);
	});

	it.each([
		['input', 'background'],
		['input', 'card'],
		['ring', 'background']
	])('control edge %s on %s is at least 3:1', (edge, surface) => {
		expect(contrast(edge, surface)).toBeGreaterThanOrEqual(3);
	});
});
