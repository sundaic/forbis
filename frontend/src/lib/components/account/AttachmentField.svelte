<script lang="ts">
	import Field from '#lib/components/Field.svelte';

	let { error }: { error?: string } = $props();
</script>

<Field
	name="berkas"
	label="Lampiran"
	type="file"
	accept="image/*,application/pdf"
	hint="Foto atau PDF, maksimal 5 MB."
	{error}
/>
