<!-- Exactly the actions the current status allows (backend/app/order/state.py). -->
<script lang="ts">
	import { CreditCard, MessageSquareWarning, Receipt, Undo2 } from '@lucide/svelte';
	import type { OrderDetail, PartyRefundOut } from '#lib/api/index.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import ConfirmForm from './ConfirmForm.svelte';

	let { order, refunds }: { order: OrderDetail; refunds: PartyRefundOut[] } = $props();

	const is = (...statuses: string[]) => statuses.includes(order.status);
	const needsAccount = $derived(refunds.some((refund) => refund.status === 'menunggu_data'));
	const visible = $derived(
		is('diajukan', 'ditawarkan', 'menunggu_bayar', 'dibayar', 'dikirim') ||
			order.dispute !== null ||
			refunds.length > 0 ||
			order.payment_status === 'success'
	);
</script>

{#if visible}
	<section
		class="space-y-2 rounded-2xl border bg-card p-3 shadow-sm sm:space-y-3 sm:rounded-3xl sm:p-6"
		aria-label="Tindakan"
	>
		{#if needsAccount}
			<p class="text-sm font-semibold">Isi rekening tujuan supaya danamu bisa dikembalikan.</p>
		{/if}
		{#if refunds.length}
			<Button
				variant={needsAccount ? 'default' : 'outline'}
				class="h-11 w-full"
				href="/pesanan/{order.id}/refund"
			>
				<Undo2 aria-hidden="true" /> Pengembalian dana
			</Button>
		{/if}

		{#if is('ditawarkan')}
			<ConfirmForm
				action="?/accept"
				label="Setujui penawaran"
				question="Harga dan ongkir di halaman ini menjadi kesepakatan, lalu kamu membayar."
				confirm="Ya, saya setuju"
			>
				<input type="hidden" name="offer_version" value={order.offer_version} />
			</ConfirmForm>
		{:else if is('menunggu_bayar')}
			<Button class="h-12 w-full text-base font-bold" href="/pesanan/{order.id}/bayar">
				<CreditCard aria-hidden="true" /> Bayar sekarang
			</Button>
		{:else if is('dikirim')}
			<ConfirmForm
				action="?/complete"
				label="Pesanan sudah diterima"
				question="Pastikan barang atau jasanya sudah sesuai. Setelah selesai, dana diteruskan ke penjual."
				confirm="Ya, selesaikan pesanan"
			/>
			{#if !order.extended_at}
				<ConfirmForm
					action="?/extend"
					tone="outline"
					label="Belum sampai? Perpanjang waktu"
					question="Batas selesai otomatis diperpanjang. Hanya bisa sekali."
					confirm="Ya, perpanjang"
				/>
			{/if}
		{/if}

		{#if order.dispute}
			<Button variant="outline" class="h-11 w-full" href="/pesanan/{order.id}/komplain">
				<MessageSquareWarning aria-hidden="true" /> Lihat komplain
			</Button>
		{:else if is('dibayar', 'dikirim')}
			<Button variant="ghost" class="h-11 w-full" href="/pesanan/{order.id}/komplain">
				<MessageSquareWarning aria-hidden="true" /> Ada masalah? Ajukan komplain
			</Button>
		{/if}

		{#if order.payment_status === 'success'}
			<Button variant="ghost" class="h-11 w-full" href="/pesanan/{order.id}/bukti">
				<Receipt aria-hidden="true" /> Bukti pembayaran
			</Button>
		{/if}

		{#if is('diajukan', 'ditawarkan', 'menunggu_bayar')}
			<ConfirmForm
				action="?/cancel"
				tone="destructive"
				label="Batalkan pesanan"
				question="Pesanan yang dibatalkan tidak bisa dihidupkan lagi."
				confirm="Ya, batalkan"
			/>
		{/if}
	</section>
{/if}
