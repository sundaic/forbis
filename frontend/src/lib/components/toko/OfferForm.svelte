<script lang="ts">
	import { enhance } from '$app/forms';
	import type { OrderDetail } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';

	let { order, form }: { order: OrderDetail; form: FormState | null } = $props();

	const revised = $derived(order.status === 'ditawarkan');
</script>

<form
	method="POST"
	action="?/offer"
	{@attach enhance(busy)}
	class="flex flex-col gap-4 rounded-2xl border-2 border-primary/30 bg-card p-4 shadow-md shadow-primary/10 sm:rounded-3xl sm:p-6"
>
	<h2 class="text-lg font-bold">{revised ? 'Ubah penawaran' : 'Buat penawaran'}</h2>
	{#each order.items as item (item.id)}
		<input type="hidden" name="item_id" value={item.id} />
		<Field
			name={`price_${item.id}`}
			label={`Harga satuan: ${item.name} (×${item.qty})`}
			inputmode="numeric"
			pattern="[0-9.]+"
			value={form?.values?.[`price_${item.id}`] ?? String(item.price)}
			error={form?.errors?.items}
			required
		/>
	{/each}
	{#if order.delivery_method === 'kurir'}
		<Field
			name="shipping_cost"
			label="Ongkos kirim (Rp)"
			inputmode="numeric"
			pattern="[0-9.]+"
			value={form?.values?.shipping_cost ?? (revised ? String(order.shipping_cost) : '')}
			error={form?.errors?.shipping_cost}
			hint="Isi 0 bila gratis ongkir."
			required
		/>
	{/if}
	<Field
		name="note"
		label="Catatan untuk pembeli"
		multiline
		rows={2}
		value={form?.values?.note ?? order.offer_note ?? ''}
		error={form?.errors?.note}
		maxlength={500}
	/>
	<Button type="submit" size="lg">{revised ? 'Kirim ulang penawaran' : 'Kirim penawaran'}</Button>
</form>
