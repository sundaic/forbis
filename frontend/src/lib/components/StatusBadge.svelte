<script lang="ts">
	import { statusLabel, type StatusKind, type Tone } from '#lib/labels.js';

	let { kind, value }: { kind: StatusKind; value: string } = $props();

	const tones: Record<Tone, string> = {
		neutral: 'bg-muted text-muted-foreground',
		info: 'bg-primary/10 text-primary',
		warning: 'bg-warning text-warning-foreground',
		success: 'bg-primary text-primary-foreground',
		danger: 'bg-destructive/10 text-destructive'
	};
	const status = $derived(statusLabel(kind, value));
</script>

<span
	class={[
		'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold before:size-1.5 before:shrink-0 before:rounded-full before:bg-current',
		tones[status.tone]
	]}
>
	{status.label}
</span>
