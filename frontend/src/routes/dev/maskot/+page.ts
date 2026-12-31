import { error } from '@sveltejs/kit';
import { dev } from '$app/env';

/** Development tool: renders the still pictures in static/mascot. */
export function load() {
	if (!dev) error(404, 'Halaman tidak ditemukan');
}

export const ssr = false;
