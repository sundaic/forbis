<script lang="ts">
	import type { PageProps } from './$types';
	import { ArrowLeft, MessageCircle, Truck } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import OfferForm from '#lib/components/toko/OfferForm.svelte';
	import ReasonForm from '#lib/components/toko/ReasonForm.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { DELIVERY_LABELS, statusLabel } from '#lib/labels.js';

	let { data, form }: PageProps = $props();

	const order = $derived(data.order);
	const failure = $derived(form && 'message' in form ? form : null);
	const serving = $derived(data.status === 'aktif' || data.status === 'ditangguhkan');
	const canOffer = $derived(
		data.status === 'aktif' && ['diajukan', 'ditawarkan'].includes(order.status)
	);
	const canCancel = $derived(
		serving && ['diajukan', 'ditawarkan', 'menunggu_bayar'].includes(order.status)
	);
	const canDispute = $derived(serving && ['dibayar', 'dikirim'].includes(order.status));
	const shipLabel = $derived(
		{
			kurir: 'Tandai sudah dikirim',
			ambil: 'Tandai siap diambil',
			jasa: 'Tandai selesai dikerjakan'
		}[order.delivery_method] ?? 'Tandai dikirim'
	);
	const whatsapp = $derived(order.recipient_phone.replace(/\D/g, '').replace(/^0/, '62'));
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<Button variant="ghost" href="/toko/pesanan" class="mb-2">
	<ArrowLeft class="size-4" aria-hidden="true" />Semua pesanan
</Button>
<PageHeader title={`Pesanan #${order.id}`} description={formatWib(order.created_at)} noindex>
	{#snippet actions()}<StatusBadge kind="order" value={order.status} />{/snippet}
</PageHeader>

<div class="flex flex-col gap-4">
	<FormMessage success message={form && 'success' in form ? form.success : null} />
	<FormMessage message={failure?.message} />
	{#if order.deadline_at}
		<p class="rounded-xl border border-gold/50 bg-warning/40 p-3 text-sm">
			Batas waktu tahap ini: <strong>{formatWib(order.deadline_at)}</strong>
		</p>
	{/if}

	{#if order.dispute}
		<section class="rounded-2xl border border-destructive/30 bg-destructive/10 p-4">
			<div class="flex flex-wrap items-center gap-2">
				<h2 class="font-bold">Komplain</h2>
				<StatusBadge kind="dispute" value={order.dispute.status} />
			</div>
			<p class="mt-1 text-sm">{order.dispute.reason}</p>
			{#if order.dispute.resolution}
				<p class="mt-1 text-sm"><strong>Keputusan:</strong> {order.dispute.resolution}</p>
			{:else}
				<p class="mt-2 text-sm">
					Selesaikan baik-baik dengan pembeli, lalu kirim tanggapan dan buktimu ke tim Forbis.
				</p>
				<Button variant="outline" href="/tiket/baru" class="mt-2">Kirim tanggapan ke Forbis</Button>
			{/if}
		</section>
	{/if}
	{#each data.refunds as refund (refund.id)}
		<p class="flex flex-wrap items-center gap-2 rounded-xl border bg-card p-3 text-sm">
			Refund {formatRupiah(refund.amount)}
			<StatusBadge kind="refund" value={refund.status} />
		</p>
	{/each}

	{#if canOffer}
		{#key order.offer_version}
			<OfferForm {order} form={failure} />
		{/key}
	{/if}
	{#if order.status === 'dibayar' && serving}
		<form
			method="POST"
			action="?/ship"
			{@attach enhance(busy)}
			class="flex flex-col gap-3 rounded-2xl border-2 border-primary/30 bg-card p-4 sm:p-6"
		>
			<Field
				name="tracking_note"
				label="Info pengiriman / catatan"
				placeholder="Kurir, nomor resi, atau jam pengambilan"
				value={failure?.values?.tracking_note ?? ''}
				error={failure?.errors?.tracking_note}
				maxlength={300}
			/>
			<label class="flex min-h-11 items-start gap-3 rounded-xl bg-muted p-3 text-sm">
				<input type="checkbox" required class="mt-0.5 size-5 shrink-0 accent-primary" />
				Sudah benar, pembeli akan diberi tahu. Status ini tidak bisa dikembalikan.
			</label>
			<Button type="submit" size="lg">
				<Truck class="size-4" aria-hidden="true" />{shipLabel}
			</Button>
		</form>
	{/if}

	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<h2 class="mb-2 text-lg font-bold">Barang</h2>
		<ul class="divide-y">
			{#each order.items as item (item.id)}
				<li class="flex justify-between gap-3 py-2 text-sm">
					<span>{item.name} <span class="text-muted-foreground">×{item.qty}</span></span>
					<span class="shrink-0 tabular-nums">{formatRupiah(item.price * item.qty)}</span>
				</li>
			{/each}
		</ul>
		<dl class="mt-2 grid grid-cols-[1fr_auto] gap-1 border-t pt-2 text-sm tabular-nums">
			<dt>Ongkir</dt>
			<dd class="text-right">{formatRupiah(order.shipping_cost)}</dd>
			<dt class="font-bold">Total</dt>
			<dd class="text-right font-bold">{formatRupiah(order.total)}</dd>
			{#if order.infaq_amount}
				<dt class="text-muted-foreground">Infaq</dt>
				<dd class="text-right text-muted-foreground">−{formatRupiah(order.infaq_amount)}</dd>
			{/if}
			{#if order.qris_fee_estimate}
				<dt class="text-muted-foreground">Biaya QRIS</dt>
				<dd class="text-right text-muted-foreground">−{formatRupiah(order.qris_fee_estimate)}</dd>
			{/if}
			{#if order.net_amount != null}
				<dt class="font-semibold text-primary">Kamu terima (perkiraan)</dt>
				<dd class="text-right font-semibold text-primary">{formatRupiah(order.net_amount)}</dd>
			{/if}
		</dl>
	</section>

	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<h2 class="mb-2 text-lg font-bold">Penerima</h2>
		<p class="font-semibold">{order.recipient_name} · {order.recipient_phone}</p>
		<p class="text-sm text-muted-foreground">{DELIVERY_LABELS[order.delivery_method]}</p>
		{#if order.address}<p class="text-sm">{order.address}</p>{/if}
		{#if order.note}<p class="mt-2 rounded-lg bg-muted p-2 text-sm">Catatan: {order.note}</p>{/if}
		{#if order.tracking_note}<p class="mt-2 text-sm">Info kirim: {order.tracking_note}</p>{/if}
		<Button
			variant="outline"
			href={`https://wa.me/${whatsapp}`}
			target="_blank"
			rel="noopener noreferrer"
			class="mt-3"
		>
			<MessageCircle class="size-4" aria-hidden="true" />Chat pembeli
		</Button>
	</section>

	{#if canCancel || canDispute}
		<div class="flex flex-col items-start gap-2">
			{#if canCancel}
				<ReasonForm
					action="?/cancel"
					label="Batalkan pesanan"
					warning="Pesanan yang dibatalkan tidak bisa diaktifkan lagi."
					form={failure}
				/>
			{/if}
			{#if canDispute}
				<ReasonForm
					action="?/dispute"
					label="Ajukan komplain"
					warning="Pesanan akan ditahan sampai admin memutuskan."
					form={failure}
				/>
			{/if}
		</div>
	{/if}

	<details class="rounded-2xl border bg-card p-4">
		<summary class="min-h-11 cursor-pointer font-semibold">Riwayat pesanan</summary>
		<ol class="mt-2 flex flex-col gap-3 border-l-2 pl-4 text-sm">
			{#each order.events as event, i (i)}
				<li>
					<p class="font-semibold">{statusLabel('order', event.to_status).label}</p>
					<p class="text-xs text-muted-foreground">{formatWib(event.created_at)} · {event.actor}</p>
					{#if event.reason}<p>{event.reason}</p>{/if}
				</li>
			{/each}
		</ol>
	</details>
</div>
