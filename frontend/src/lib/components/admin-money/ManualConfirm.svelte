<!-- Marks a payment as paid from a transfer the webhook never reported. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import Fold from './Fold.svelte';

	let { paymentId, amount }: { paymentId: number; amount?: number } = $props();
</script>

<Fold title="Konfirmasi manual">
	<form
		method="post"
		action="?/confirmManual"
		enctype="multipart/form-data"
		{@attach enhance(busy)}
		class="grid grid-cols-1 gap-3 sm:grid-cols-2"
	>
		<input type="hidden" name="payment_id" value={paymentId} />
		<Field
			id="amount-{paymentId}"
			name="amount_received"
			label="Nominal yang diterima (Rp)"
			type="number"
			min="1"
			value={amount}
			required
		/>
		<Field
			id="ref-{paymentId}"
			name="manual_ref"
			label="Nomor referensi mutasi"
			minlength={3}
			maxlength={100}
			required
		/>
		<Field
			id="proof-{paymentId}"
			name="proof"
			label="Bukti mutasi"
			type="file"
			accept="image/*,application/pdf"
			required
		/>
		<div class="flex items-end">
			<Button type="submit" class="min-h-11 px-5">Lanjut periksa</Button>
		</div>
	</form>
</Fold>
