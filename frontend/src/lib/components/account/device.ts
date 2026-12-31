/** "Chrome di Android" from a user agent; good enough to recognise your own devices. */
export function deviceLabel(userAgent: string): string {
	const find = (table: [RegExp, string][]) => table.find(([p]) => p.test(userAgent))?.[1];
	const browser = find([
		[/Edg\//, 'Edge'],
		[/OPR\//, 'Opera'],
		[/Firefox\//, 'Firefox'],
		[/Chrome\//, 'Chrome'],
		[/Safari\//, 'Safari']
	]);
	const system = find([
		[/Android/, 'Android'],
		[/iPhone|iPad/, 'iOS'],
		[/Windows/, 'Windows'],
		[/Mac OS X/, 'macOS'],
		[/Linux/, 'Linux']
	]);
	return [browser, system].filter(Boolean).join(' di ') || 'Perangkat tidak dikenal';
}
