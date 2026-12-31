<script lang="ts">
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';

	let { error, note }: { error?: string; note?: string } = $props();
</script>

<form
	method="POST"
	action="?/proof"
	enctype="multipart/form-data"
	{@attach enhance(busy)}
	class="space-y-3 border-t pt-4 text-left"
>
	<h2 class="font-bold">Unggah bukti bayar</h2>
	<Field
		name="proof"
		label="Foto atau tangkapan layar"
		type="file"
		accept="image/*,application/pdf"
		required
		{error}
	/>
	<Field name="note" label="Catatan" value={note} maxlength={300} />
	<Button type="submit" class="h-11 w-full">Kirim bukti</Button>
</form>
