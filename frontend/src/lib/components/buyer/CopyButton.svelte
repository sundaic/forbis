<script lang="ts">
	import { Check, Copy } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let { value, label }: { value: string; label: string } = $props();

	// The clipboard needs JavaScript (and a secure context): no button without it.
	let supported = $state(false);
	let copied = $state(false);
	onMount(() => {
		supported = Boolean(navigator.clipboard);
	});

	async function copy() {
		try {
			await navigator.clipboard.writeText(value);
			copied = true;
		} catch {
			// Permission refused: the number stays on screen to be copied by hand.
			supported = false;
		}
	}
</script>

{#if supported}
	<Button variant="outline" class="h-11 px-4" onclick={copy}>
		{#if copied}<Check aria-hidden="true" />{:else}<Copy aria-hidden="true" />{/if}
		<span aria-live="polite">{copied ? 'Tersalin' : label}</span>
	</Button>
{/if}
