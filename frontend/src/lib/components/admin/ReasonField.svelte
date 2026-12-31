<script lang="ts">
	import Field from '#lib/components/Field.svelte';
	import type { AdminForm } from './types.js';

	let {
		prefix,
		state,
		name = 'reason',
		label = 'Alasan',
		hint = 'Tercatat di log audit.'
	}: {
		/** Keeps element ids unique when several forms share a page. */
		prefix: string;
		state: AdminForm;
		name?: string;
		label?: string;
		hint?: string;
	} = $props();
</script>

<Field
	id="{prefix}-{name}"
	{name}
	{label}
	{hint}
	multiline
	rows={2}
	required
	minlength={3}
	maxlength={500}
	value={state.values?.[name] ?? ''}
	error={state.errors?.[name]}
/>
