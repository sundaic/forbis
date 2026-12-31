/** The visitor's choice to stop all running animation (WCAG 2.2.2), kept in this browser. */
const KEY = 'forbis-jeda-gerak';

export const motion = $state({ paused: false });

/** Call once in the browser. Reduced motion starts paused; a stored choice wins. */
export function loadMotion() {
	let stored: string | null = null;
	try {
		stored = localStorage.getItem(KEY);
	} catch {
		// Storage blocked: fall back to the system preference.
	}
	motion.paused = stored
		? stored === '1'
		: window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function toggleMotion() {
	motion.paused = !motion.paused;
	try {
		localStorage.setItem(KEY, motion.paused ? '1' : '0');
	} catch {
		// Storage blocked: the choice lasts for this visit only.
	}
}
