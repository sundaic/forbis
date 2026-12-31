<script lang="ts">
	import Field from '#lib/components/Field.svelte';

	let {
		name = 'code',
		id = name,
		label = 'Kode 6 digit',
		hint,
		error
	}: { name?: string; id?: string; label?: string; hint?: string; error?: string } = $props();
</script>

<Field
	{name}
	{id}
	{label}
	{hint}
	{error}
	required
	inputmode="numeric"
	autocomplete="one-time-code"
	pattern={'[0-9]{6}'}
	maxlength={6}
	placeholder="••••••"
	class="text-center text-2xl font-bold tracking-[0.4em] tabular-nums"
/>
