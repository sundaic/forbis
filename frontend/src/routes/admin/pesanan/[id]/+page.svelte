<script lang="ts">
	import type { PageProps } from './$types';
	import { ArrowLeft, ReceiptText, Truck } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Facts from '#lib/components/admin/Facts.svelte';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { DELIVERY_LABELS, statusLabel } from '#lib/labels.js';

	let { data, form }: PageProps = $props();

	const order = $derived(data.order);
	const role = $derived(data.user?.role);
	const can = $derived({
		verify: role === 'verifikator' || role === 'superadmin',
		finance: role === 'keuangan' || role === 'superadmin'
	});
	const seller = $derived(order.business_name ?? `Usaha #${order.business_id}`);
	const buyer = $derived(`${order.recipient_name} (pembeli #${order.buyer_id})`);
	const unpaid = $derived(['diajukan', 'ditawarkan', 'menunggu_bayar'].includes(order.status));
	const actionable = $derived(
		(can.verify && (order.status === 'dikirim' || unpaid)) ||
			(can.finance && order.status === 'selesai')
	);
	import { resolve } from '$app/paths';
	import Section from '#lib/components/admin/Section.svelte';
</script>

{#snippet decision(action: string, label: string, target: string)}
	<Fold title={label}>
		<form method="post" action="?/{action}" {@attach enhance(busy)} class="flex flex-col gap-3">
			<input type="hidden" name="total" value={order.total} />
			<input type="hidden" name="target" value={target} />
			{#if action === 'refund'}
				<Field
					name="fault"
					label="Pihak yang bersalah"
					required
					options={[
						{ value: 'seller', label: 'Penjual' },
						{ value: 'platform', label: 'Forbis' }
					]}
				/>
			{/if}
			<Field
				id="reason-{action}"
				name="reason"
				label="Alasan"
				multiline
				rows={2}
				minlength={3}
				maxlength={500}
				required
			/>
			<Button type="submit" class="min-h-11 self-start px-5">Lanjut periksa</Button>
		</form>
	</Fold>
{/snippet}

<PageHeader title="Pesanan #{order.id}" description={formatWib(order.created_at)} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/pesanan')}>
			<ArrowLeft aria-hidden="true" /> Daftar pesanan
		</Button>
		<StatusBadge kind="order" value={order.status} />
	{/snippet}
</PageHeader>
<Notices {form} />

<div class={['grid grid-cols-1 gap-3 xl:items-start', actionable && 'xl:grid-cols-[1fr_22rem]']}>
	<div class="flex min-w-0 flex-col gap-3">
		<Section title="Penerima dan pengiriman" icon={Truck}>
			<Facts
				items={[
					['Penjual', seller],
					['Pembeli', buyer],
					['Telepon penerima', order.recipient_phone],
					['Pengiriman', DELIVERY_LABELS[order.delivery_method] ?? order.delivery_method],
					['Alamat', order.address],
					['Catatan', order.note],
					['Pelacakan', order.tracking_note],
					['Pembayaran', order.payment_status && statusLabel('payment', order.payment_status).label]
				]}
			/>
		</Section>
		<Section title="Rincian" icon={ReceiptText}>
			<ul class="flex flex-col gap-2 tabular-nums">
				{#each order.items as item (item.id)}
					<li class="flex justify-between gap-3">
						<span class="min-w-0 break-words">{item.qty} × {item.name}</span>
						<span>{formatRupiah(item.price * item.qty)}</span>
					</li>
				{/each}
				<li class="flex justify-between gap-3 text-muted-foreground">
					<span>Ongkir</span><span>{formatRupiah(order.shipping_cost)}</span>
				</li>
				<li class="flex justify-between gap-3 border-t pt-2 font-bold">
					<span>Total</span><span>{formatRupiah(order.total)}</span>
				</li>
				<li class="flex justify-between gap-3 text-sm text-muted-foreground">
					<span>Infaq dari penjual</span><span>{formatRupiah(order.infaq_amount)}</span>
				</li>
			</ul>
		</Section>
		<Fold title="Riwayat status">
			<ol class="flex flex-col gap-2 text-sm">
				{#each order.events as event, index (index)}
					<li>
						<span class="font-semibold">{statusLabel('order', event.to_status).label}</span>
						· {formatWib(event.created_at)} · oleh {event.actor}
						{#if event.reason}<span class="block text-muted-foreground">{event.reason}</span>{/if}
					</li>
				{/each}
			</ol>
		</Fold>
	</div>
	{#if actionable}
		<aside
			aria-label="Tindakan"
			class="flex min-w-0 flex-col gap-2 xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
		>
			{#if can.verify && order.status === 'dikirim'}
				{@render decision('complete', 'Selesaikan pesanan', `Saldo ${seller}`)}
			{/if}
			{#if can.verify && unpaid}
				{@render decision('cancel', 'Batalkan pesanan', `Pesanan ${buyer}`)}
			{/if}
			{#if can.finance && order.status === 'selesai'}
				{@render decision('refund', 'Refund ke pembeli', buyer)}
			{/if}
		</aside>
	{/if}
</div>
