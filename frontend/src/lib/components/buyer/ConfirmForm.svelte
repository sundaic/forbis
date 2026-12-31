<!-- A POST with a second, explicit step. Plain <details>, so it works without JavaScript. -->
<script lang="ts">
	import type { Snippet } from 'svelte';
	import { enhance } from '$app/forms';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';

	let {
		action,
		label,
		question,
		confirm,
		tone = 'default',
		children
	}: {
		action: string;
		label: string;
		question: string;
		confirm: string;
		tone?: 'default' | 'outline' | 'destructive';
		children?: Snippet;
	} = $props();

	const TONES = {
		default: 'border-transparent bg-primary text-primary-foreground hover:bg-primary/80',
		outline: 'border-border bg-background hover:bg-muted',
		destructive: 'border-transparent bg-destructive/10 text-destructive hover:bg-destructive/20'
	};
</script>

<form method="POST" {action} {@attach enhance(busy)} class="w-full">
	<details class="group">
		<summary
			class={[
				'flex h-11 cursor-pointer list-none items-center justify-center rounded-lg border text-sm font-medium focus-visible:ring-3 focus-visible:ring-ring/50 [&::-webkit-details-marker]:hidden',
				TONES[tone]
			]}
		>
			{label}
		</summary>
		<div class="mt-2 space-y-3 rounded-xl border bg-muted/50 p-3">
			<p class="text-sm">{question}</p>
			{@render children?.()}
			<Button
				type="submit"
				variant={tone === 'destructive' ? 'destructive' : 'default'}
				class="h-11 w-full"
			>
				{confirm}
			</Button>
		</div>
	</details>
</form>
