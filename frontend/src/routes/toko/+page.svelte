<script lang="ts">
	import type { PageProps } from './$types';
	import {
		ArrowRight,
		CircleAlert,
		Package,
		PartyPopper,
		Plus,
		Settings,
		ShoppingBag,
		Store,
		Wallet
	} from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();

	// What a suspended seller cannot act on; the layout banner explains the suspension itself.
	const FROZEN = [
		'suspended',
		'orders_to_offer',
		'agreement_required',
		'agreement_pending',
		'nib_missing',
		'shop_closed'
	];

	const links: Record<string, string> = {
		orders_to_offer: '/toko/pesanan?status=diajukan',
		orders_to_ship: '/toko/pesanan?status=dibayar',
		open_disputes: '/toko/pesanan?status=komplain',
		agreement_required: '/toko/perjanjian',
		agreement_pending: '/toko/perjanjian',
		nib_missing: '/toko/pengaturan',
		payout_held: '/toko/saldo',
		shop_closed: '/toko/pengaturan'
	};
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

{#if !data.overview}
	<PageHeader title="Kemitraan berakhir" noindex />
	<Empty
		title="Usaha kamu sudah ditutup"
		description="Riwayat pesanan dan perjanjian masih bisa kamu lihat."
		icon={Store}
	>
		<Button href="/toko/pesanan">Lihat riwayat pesanan</Button>
		<Button variant="outline" href="/toko/perjanjian">Perjanjian</Button>
	</Empty>
{:else}
	{const overview = $derived(data.overview)}
	{const actions = $derived(
		data.status === 'ditangguhkan'
			? overview.actions.filter((action) => !FROZEN.includes(action.code))
			: overview.actions
	)}
	<PageHeader title={overview.business.name ?? 'Toko saya'} noindex>
		{#snippet actions()}
			{#if overview.business.slug && data.status === 'aktif'}
				<Button variant="outline" href={`/usaha/${overview.business.slug}`}>Lihat toko</Button>
			{/if}
			{#if data.status === 'aktif'}
				<Button href="/toko/produk/baru">
					<Plus class="size-4" aria-hidden="true" />Tambah produk
				</Button>
			{/if}
		{/snippet}
	</PageHeader>

	<section aria-labelledby="todo" class="mb-6">
		<h2 id="todo" class="mb-3 text-lg font-bold">Perlu tindakan</h2>
		{#if actions.length}
			<ul class="grid grid-cols-1 gap-3 sm:grid-cols-2">
				{#each actions as action (action.code)}
					<li>
						<a
							href={links[action.code] ?? '/toko'}
							class="flex h-full min-h-16 items-center gap-3 rounded-2xl border border-gold/50 bg-warning/40 p-4 hover:bg-warning/70"
						>
							<CircleAlert class="size-5 shrink-0 text-warning-foreground" aria-hidden="true" />
							<span class="flex-1 text-sm font-semibold">{action.message}</span>
							{#if action.count}
								<span
									class="rounded-full bg-card px-2.5 py-0.5 text-sm font-bold text-warning-foreground"
								>
									{action.count}
								</span>
							{/if}
							<ArrowRight class="size-4 shrink-0" aria-hidden="true" />
						</a>
					</li>
				{/each}
			</ul>
		{:else}
			<p class="flex items-center gap-2 rounded-2xl border bg-card p-4 text-sm">
				<PartyPopper class="size-5 text-primary" aria-hidden="true" />
				{data.status === 'ditangguhkan'
					? 'Tidak ada pesanan berjalan yang perlu kamu urus.'
					: 'Semua beres. Tidak ada yang perlu kamu kerjakan sekarang.'}
			</p>
		{/if}
	</section>

	<ul class="mb-3 grid grid-cols-3 gap-2 sm:mb-6 sm:gap-3">
		{#each [{ label: 'Saldo', value: formatRupiah(overview.balance), href: '/toko/saldo', icon: Wallet }, { label: 'Produk aktif', value: overview.activeProducts, href: '/toko/produk', icon: Package }, { label: 'Total pesanan', value: overview.orderCount, href: '/toko/pesanan', icon: ShoppingBag }] as stat (stat.label)}
			<li>
				<a
					href={stat.href}
					class="block h-full rounded-xl border bg-card p-2 hover:border-primary sm:rounded-2xl sm:p-4"
				>
					<span class="flex items-center gap-2 text-[0.7rem] text-muted-foreground sm:text-sm">
						<stat.icon class="hidden size-4 sm:block" aria-hidden="true" />{stat.label}
					</span>
					<span class="block text-sm font-bold text-primary tabular-nums sm:mt-1 sm:text-2xl">
						{stat.value}
					</span>
				</a>
			</li>
		{/each}
	</ul>

	<section aria-labelledby="recent" class="rounded-2xl border bg-card p-4 sm:p-6">
		<div class="mb-2 flex items-center justify-between gap-2">
			<h2 id="recent" class="text-lg font-bold">Pesanan terbaru</h2>
			<Button variant="ghost" href="/toko/pengaturan">
				<Settings class="size-4" aria-hidden="true" />Pengaturan toko
			</Button>
		</div>
		{#if overview.orders.length}
			<ul class="divide-y">
				{#each overview.orders as order (order.id)}
					<li>
						<a
							href={`/toko/pesanan/${order.id}`}
							class="flex min-h-14 flex-wrap items-center justify-between gap-2 py-3 hover:text-primary"
						>
							<span>
								<span class="font-semibold">Pesanan #{order.id}</span>
								<span class="block text-xs text-muted-foreground">
									{formatWib(order.created_at)}
								</span>
							</span>
							<span class="flex items-center gap-3">
								<span class="font-semibold tabular-nums">{formatRupiah(order.total)}</span>
								<StatusBadge kind="order" value={order.status} />
							</span>
						</a>
					</li>
				{/each}
			</ul>
		{:else}
			<p class="py-6 text-center text-sm text-muted-foreground">
				Belum ada pesanan. Bagikan tautan tokomu supaya pembeli mampir.
			</p>
		{/if}
	</section>
{/if}
