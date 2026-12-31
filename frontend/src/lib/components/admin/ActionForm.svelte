<!--
  One admin action. Folded by default, so opening it and pressing the button inside is the
  confirmation step for anything hard to undo; works without JavaScript.
-->
<script lang="ts">
	import type { Snippet } from 'svelte';
	import { ChevronDown } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { AdminForm } from './types.js';

	let {
		id,
		action,
		title,
		submit = title,
		description,
		danger = false,
		open = false,
		multipart = false,
		form,
		children
	}: {
		id: string;
		action: string;
		title: string;
		submit?: string;
		description?: string;
		danger?: boolean;
		open?: boolean;
		multipart?: boolean;
		form: AdminForm | null;
		/** Gets the state of this form only: empty unless it was the one that failed. */
		children?: Snippet<[AdminForm]>;
	} = $props();

	const state = $derived<AdminForm>(form?.id === id ? form : {});
</script>

<details
	class={[
		'group rounded-2xl border bg-card shadow-sm open:shadow-md',
		danger && 'border-destructive/30'
	]}
	open={open || Boolean(state.message)}
>
	<summary
		class={[
			'flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 rounded-2xl px-4 text-sm font-semibold [&::-webkit-details-marker]:hidden',
			danger && 'text-destructive'
		]}
	>
		{title}
		<ChevronDown class="size-4 shrink-0 group-open:rotate-180" aria-hidden="true" />
	</summary>
	<form
		method="post"
		{action}
		enctype={multipart ? 'multipart/form-data' : undefined}
		{@attach enhance(busy)}
		class="flex flex-col gap-3 border-t p-4"
	>
		<input type="hidden" name="form_id" value={id} />
		{#if description}<p class="text-sm text-muted-foreground">{description}</p>{/if}
		<FormMessage message={state.message} />
		{@render children?.(state)}
		<Button
			type="submit"
			variant={danger ? 'destructive' : 'default'}
			class="min-h-11 self-start px-4"
		>
			{submit}
		</Button>
	</form>
</details>
