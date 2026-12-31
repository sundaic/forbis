<script lang="ts">
	import { Clock } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import { formatWib } from '#lib/format.js';

	let { until, onexpire }: { until: string; onexpire?: () => void } = $props();

	let now = $state<number | null>(null);
	const left = $derived(
		now === null ? null : Math.max(0, Math.floor((Date.parse(until) - now) / 1000))
	);
	const text = $derived.by(() => {
		if (left === null) return '';
		const two = (n: number) => String(n).padStart(2, '0');
		const hours = Math.floor(left / 3600);
		const rest = `${two(Math.floor(left / 60) % 60)}:${two(left % 60)}`;
		return hours ? `${hours}:${rest}` : rest;
	});

	onMount(() => {
		now = Date.now();
		const timer = setInterval(() => {
			const before = left;
			now = Date.now();
			if (before !== 0 && left === 0) onexpire?.();
		}, 1000);
		return () => clearInterval(timer);
	});
</script>

<div class="flex flex-col items-center gap-0.5 text-sm">
	{#if left !== null}
		<p class="flex items-center gap-1.5 font-semibold" role="timer">
			<Clock class="size-4 text-warning-foreground" aria-hidden="true" />
			Sisa waktu <span class="text-lg tabular-nums">{text}</span>
		</p>
	{/if}
	<p class="text-xs text-muted-foreground">Berlaku sampai {formatWib(until)}</p>
</div>
