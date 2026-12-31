<script lang="ts">
	import { MessageCircle, Route, Store } from '@lucide/svelte';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import OrderActions from '#lib/components/buyer/OrderActions.svelte';
	import OrderItems from '#lib/components/buyer/OrderItems.svelte';
	import OrderTimeline from '#lib/components/buyer/OrderTimeline.svelte';
	import RecipientCard from '#lib/components/buyer/RecipientCard.svelte';
	import StatusPanel from '#lib/components/buyer/StatusPanel.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const order = $derived(data.order);
	const success = $derived(form && 'success' in form ? form.success : undefined);
	const failure = $derived(form && 'message' in form ? form : undefined);
	const whatsapp = $derived(
		order.business_whatsapp &&
			`https://wa.me/${order.business_whatsapp.replace(/\D/g, '')}?text=${encodeURIComponent(
				`Assalamu'alaikum, saya mau bertanya soal pesanan Forbis #${order.id}.`
			)}`
	);
	const card = 'rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6';
</script>

<BackLink href="/pesanan" label="Semua pesanan" />
<PageHeader title="Pesanan #{order.id}" description="Dibuat {formatWib(order.created_at)}" noindex>
	{#snippet actions()}
		<StatusBadge kind="order" value={order.status} />
	{/snippet}
</PageHeader>

<div class="mb-3 space-y-2 sm:mb-4 sm:space-y-3">
	<FormMessage message={success} success />
	<FormMessage message={failure?.message} />
	{#if data.isNew && order.status === 'diajukan' && !form}
		<FormMessage message="Pesanan terkirim. Tunggu penawaran harga dari penjual, ya." success />
	{/if}
	<StatusPanel {order} />
</div>

<div class="grid grid-cols-1 items-start gap-4 lg:grid-cols-[1fr_22rem]">
	<div class="space-y-4">
		<section class={card}>
			<div class="mb-3 flex flex-wrap items-center justify-between gap-2">
				<h2 class="flex items-center gap-2 font-bold">
					<Store class="size-5 text-primary" aria-hidden="true" />
					{#if order.business_slug}
						<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
						<a class="hover:underline" href="/usaha/{order.business_slug}">{order.business_name}</a>
					{:else}
						{order.business_name ?? 'Usaha'}
					{/if}
				</h2>
				{#if whatsapp}
					<Button
						variant="outline"
						class="h-11 px-4"
						href={whatsapp}
						target="_blank"
						rel="noopener noreferrer"
					>
						<MessageCircle aria-hidden="true" /> Chat WhatsApp
					</Button>
				{/if}
			</div>
			<OrderItems
				items={order.items}
				subtotal={order.subtotal}
				shipping={order.offer_version === 0 && order.delivery_method === 'kurir'
					? null
					: order.shipping_cost}
				infaq={order.infaq_amount}
			/>
			{#if order.offer_note}
				<p class="mt-3 rounded-xl bg-muted p-3 text-sm whitespace-pre-line">
					<span class="font-semibold">Catatan penjual:</span>
					{order.offer_note}
				</p>
			{/if}
		</section>
		<RecipientCard {order} form={failure} />
	</div>

	<div class="order-first space-y-4 lg:order-none">
		<OrderActions {order} refunds={data.refunds} />
		<section class={card}>
			<h2 class="mb-3 flex items-center gap-2 font-bold sm:mb-4">
				<Route class="size-5 text-primary" aria-hidden="true" /> Perjalanan pesanan
			</h2>
			<OrderTimeline status={order.status} events={order.events} />
		</section>
	</div>
</div>
