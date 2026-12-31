<!-- Who receives the order; editable only until the seller sends an offer. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import type { OrderDetail } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';
	import { DELIVERY_LABELS } from '#lib/labels.js';

	let { order, form }: { order: OrderDetail; form?: FormState } = $props();
</script>

<section class="rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6">
	<h2 class="mb-3 font-bold">Penerima</h2>
	<dl class="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
		<div>
			<dt class="text-muted-foreground">Cara terima</dt>
			<dd class="font-medium">{DELIVERY_LABELS[order.delivery_method] ?? 'Lainnya'}</dd>
		</div>
		<div>
			<dt class="text-muted-foreground">Nama dan HP</dt>
			<dd class="font-medium">{order.recipient_name} · {order.recipient_phone}</dd>
		</div>
		{#if order.address}
			<div class="sm:col-span-2">
				<dt class="text-muted-foreground">Alamat</dt>
				<dd class="font-medium whitespace-pre-line">{order.address}</dd>
			</div>
		{/if}
		{#if order.note}
			<div class="sm:col-span-2">
				<dt class="text-muted-foreground">Catatanmu</dt>
				<dd class="font-medium whitespace-pre-line">{order.note}</dd>
			</div>
		{/if}
		{#if order.tracking_note}
			<div class="sm:col-span-2">
				<dt class="text-muted-foreground">Info pengiriman dari penjual</dt>
				<dd class="font-medium whitespace-pre-line">{order.tracking_note}</dd>
			</div>
		{/if}
	</dl>

	{#if order.status === 'diajukan'}
		<details class="mt-3 border-t pt-1" open={form?.values?.recipient_name !== undefined}>
			<summary class="flex min-h-11 cursor-pointer items-center text-sm font-semibold text-primary">
				Ubah data penerima
			</summary>
			<form method="POST" action="?/update" {@attach enhance(busy)} class="space-y-4 pt-2">
				<Field
					name="recipient_name"
					label="Nama penerima"
					value={form?.values?.recipient_name ?? order.recipient_name}
					error={form?.errors?.recipient_name}
					required
					minlength={2}
					maxlength={100}
				/>
				<Field
					name="recipient_phone"
					label="Nomor HP"
					type="tel"
					value={form?.values?.recipient_phone ?? order.recipient_phone}
					error={form?.errors?.recipient_phone}
					required
					maxlength={20}
				/>
				<Field
					name="address"
					label="Alamat lengkap"
					multiline
					rows={3}
					value={form?.values?.address ?? order.address}
					error={form?.errors?.address}
					required={order.delivery_method === 'kurir'}
					minlength={5}
					maxlength={500}
				/>
				<Button type="submit" class="h-11 px-5">Simpan</Button>
			</form>
		</details>
	{/if}
</section>
