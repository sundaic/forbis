import { describe, expect, it } from 'vitest';
import { deviceLabel } from './device.js';

describe('deviceLabel', () => {
	it('prefers the specific browser and system over the ones it imitates', () => {
		const edge = 'Mozilla/5.0 (Linux; Android 14) Chrome/130.0 Safari/537.36 Edg/130.0';
		expect(deviceLabel(edge)).toBe('Edge di Android');
	});

	it('says so when the agent is unknown', () => {
		expect(deviceLabel('node')).toBe('Perangkat tidak dikenal');
	});
});
