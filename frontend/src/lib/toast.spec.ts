import { afterEach, describe, expect, it, vi } from 'vitest';
import { toast, toasts } from './toast.svelte.js';

describe('toast', () => {
	afterEach(() => {
		toasts.length = 0;
		vi.useRealTimers();
	});

	it('keeps errors but removes successes after a moment', () => {
		vi.useFakeTimers();
		toast('gagal');
		toast('tersimpan', true);

		vi.advanceTimersByTime(6_000);

		expect(toasts.map((item) => item.message)).toEqual(['gagal']);
	});

	it('does not stack repeats and caps the pile', () => {
		for (const message of ['a', 'b', 'a', 'c', 'd']) toast(message);

		expect(toasts.map((item) => item.message)).toEqual(['a', 'c', 'd']);
	});
});
