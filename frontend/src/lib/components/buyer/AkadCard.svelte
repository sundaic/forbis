<!-- The agreement in plain words, shown before money moves (docs/syariah.md). -->
<script lang="ts">
	import { ScrollText } from '@lucide/svelte';
	import type { OrderDetail, PaymentOut } from '#lib/api/index.js';
	import { formatRupiah } from '#lib/format.js';
	import { DELIVERY_LABELS } from '#lib/labels.js';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import OrderItems from './OrderItems.svelte';

	let { order, payment }: { order: OrderDetail; payment: PaymentOut | null } = $props();

	const akad = $derived(
		order.delivery_method === 'jasa'
			? 'Akad ijarah (jasa)'
			: 'Akad jual beli (bai’; salam atau istishna’ bila dibuat dulu)'
	);
	const qrisFee = $derived(payment?.fee_by === 'buyer' ? (payment.admin_fee ?? 0) : 0);
</script>

<section
	class="rounded-2xl border-2 border-gold/60 bg-card p-4 sm:rounded-3xl sm:p-6"
	aria-labelledby="akad"
>
	<div class="mb-3 flex items-start gap-2">
		<div class="min-w-0 flex-1">
			<h2 id="akad" class="mb-1 flex items-center gap-2 text-lg font-bold">
				<ScrollText class="size-5 text-primary" aria-hidden="true" /> Ringkasan akad
			</h2>
			<p class="text-sm text-muted-foreground">
				{akad} antara kamu dan {order.business_name ?? 'penjual'}. Serah terima:
				{DELIVERY_LABELS[order.delivery_method] ?? 'sesuai kesepakatan'}.
			</p>
		</div>
		<Mascot pose="ustadz-point" class="size-16 sm:size-20" />
	</div>
	<OrderItems
		items={order.items}
		subtotal={order.subtotal}
		shipping={order.shipping_cost}
		infaq={order.infaq_amount}
	/>
	{#if payment?.total_amount}
		<dl class="mt-3 space-y-1 border-t pt-3 text-sm">
			{#if qrisFee}
				<div class="flex justify-between">
					<dt class="text-muted-foreground">Biaya QRIS</dt>
					<dd class="tabular-nums">{formatRupiah(qrisFee)}</dd>
				</div>
			{/if}
			{#if payment.amount_uniq}
				<div class="flex justify-between">
					<dt class="text-muted-foreground">Kode unik</dt>
					<dd class="tabular-nums">{formatRupiah(payment.amount_uniq)}</dd>
				</div>
			{/if}
			<div class="flex justify-between font-bold">
				<dt>Dibayar lewat QRIS</dt>
				<dd class="tabular-nums">{formatRupiah(payment.total_amount)}</dd>
			</div>
		</dl>
	{/if}
	<p class="mt-3 text-xs text-muted-foreground">
		Tanpa riba dan tanpa biaya tersembunyi. Dana dititipkan di Forbis sampai pesanan selesai; kamu
		berhak komplain (khiyar) bila barang atau jasa cacat atau tidak sesuai.
	</p>
</section>
