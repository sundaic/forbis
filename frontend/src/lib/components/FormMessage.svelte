<!--
  The result of an action. Without JavaScript it is printed in place; with it, it becomes a toast,
  so it is seen even when the form is far down the page.
-->
<script lang="ts">
	import { CircleAlert, CircleCheck } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { toast } from '#lib/toast.svelte.js';

	let { message, success = false }: { message?: string | null; success?: boolean } = $props();

	let hydrated = $state(false);
	onMount(() => void (hydrated = true));

	$effect(() => {
		// A new action result re-announces the same text. Deferred one tick: while the page updates,
		// the old branch is still mounted with the old message and would bring it back.
		void page.form;
		const text = message;
		const good = success;
		if (!text) return;
		const timer = setTimeout(() => toast(text, good), 0);
		return () => clearTimeout(timer);
	});
</script>

{#if message && !hydrated}
	<p
		class={[
			'flex items-start gap-2 rounded-lg border p-3 text-sm font-medium',
			success
				? 'border-primary/30 bg-primary/10 text-primary'
				: 'border-destructive/30 bg-destructive/10 text-destructive'
		]}
	>
		{#if success}
			<CircleCheck class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
		{:else}
			<CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
		{/if}
		{message}
	</p>
{/if}
