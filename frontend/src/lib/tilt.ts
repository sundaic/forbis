/**
 * Cards with `.lift` lean towards the mouse. One listener for the whole app, so every page gets it
 * without wiring; the look lives in layout.css.
 */
export function tiltCards() {
	const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
	let card: HTMLElement | null = null;
	const flatten = () => {
		for (const name of ['--tilt-x', '--tilt-y']) card?.style.removeProperty(name);
		card = null;
	};
	const move = (event: PointerEvent) => {
		if (event.pointerType !== 'mouse' || calm.matches) return;
		const next = (event.target as Element).closest<HTMLElement>('.lift');
		if (next !== card) flatten();
		if (!next) return;
		card = next;
		const box = next.getBoundingClientRect();
		const x = (event.clientX - box.left) / box.width;
		const y = (event.clientY - box.top) / box.height;
		// Wide cards lean less, or their edges would swing too far.
		const reach = Math.min(9, 2400 / Math.max(box.width, box.height));
		next.style.setProperty('--tilt-x', `${(0.5 - y) * reach}deg`);
		next.style.setProperty('--tilt-y', `${(x - 0.5) * reach}deg`);
		next.style.setProperty('--glare-x', `${x * 100}%`);
		next.style.setProperty('--glare-y', `${y * 100}%`);
	};
	document.addEventListener('pointermove', move, { passive: true });
	document.documentElement.addEventListener('pointerleave', flatten);
	return () => {
		document.removeEventListener('pointermove', move);
		document.documentElement.removeEventListener('pointerleave', flatten);
		flatten();
	};
}
