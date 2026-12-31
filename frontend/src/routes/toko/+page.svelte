<script lang="ts">
	import type { PageProps } from './$types';
	import {
		ArrowRight,
		Banknote,
		BellRing,
		CircleAlert,
		ExternalLink,
		FileSignature,
		IdCard,
		Package,
		PartyPopper,
		PenLine,
		Plus,
		Settings,
		ShoppingBag,
		Store,
		Truck,
		Wallet
	} from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import OrderCard from '#lib/components/toko/OrderCard.svelte';
	import SectionTitle from '#lib/components/toko/SectionTitle.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah } from '#lib/format.js';
	import Mascot from '#lib/mascot/Mascot.svelte';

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

	const icons: Record<string, typeof Store> = {
		orders_to_offer: PenLine,
		orders_to_ship: Truck,
		agreement_required: FileSignature,
		agreement_pending: FileSignature,
		nib_missing: IdCard,
		payout_held: Banknote,
		shop_closed: Store
	};
</script>

<svelte:head>
	{#if data.overview}
		<title>{data.overview.business.name ?? 'Toko saya'} — Forbis</title>
		<meta name="robots" content="noindex" />
	{/if}
</svelte:head>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

{#if !data.overview}
	<PageHeader title="Kemitraan berakhir" noindex />
	<Empty
		title="Usaha kamu sudah ditutup"
		description="Riwayat pesanan dan perjanjian masih bisa kamu lihat."
		mascot="santriwati-wave"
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
	<section
		class="panel-brand pattern-stars mb-3 overflow-hidden rounded-2xl p-4 sm:mb-6 sm:rounded-3xl sm:p-7"
		aria-labelledby="store"
	>
		<div class="relative pr-20 sm:min-h-32 sm:pr-40">
			<div class="rise">
				<p class="text-xs text-primary-foreground/85 sm:text-sm">Assalamu’alaikum,</p>
				<h1
					id="store"
					class="text-[clamp(1.35rem,1.1rem+1.4vw,2.1rem)] leading-tight font-extrabold tracking-tight break-words"
				>
					{overview.business.name ?? 'Toko saya'}
				</h1>
				<div class="mt-2 flex flex-wrap gap-2 sm:mt-4">
					{#if data.status === 'aktif'}
						<Button href="/toko/produk/baru" class="bg-card text-primary hover:bg-card/90">
							<Plus class="size-4" aria-hidden="true" />Tambah produk
						</Button>
						{#if overview.business.slug}
							<Button
								variant="outline"
								href={`/usaha/${overview.business.slug}`}
								class="border-primary-foreground/50 bg-transparent hover:bg-primary-foreground/15 hover:text-primary-foreground"
							>
								<ExternalLink class="size-4" aria-hidden="true" />Lihat toko
							</Button>
						{/if}
					{/if}
				</div>
			</div>
			<Mascot
				pose="santriwati-wave"
				class="pop-in absolute -top-1 -right-3 size-24 sm:-top-3 sm:right-0 sm:size-40"
			/>
		</div>

		<ul class="mt-3 grid grid-cols-3 gap-2 sm:mt-4 sm:gap-3">
			{#each [{ label: 'Saldo', value: formatRupiah(overview.balance), href: '/toko/saldo', icon: Wallet }, { label: 'Produk aktif', value: overview.activeProducts, href: '/toko/produk', icon: Package }, { label: 'Total pesanan', value: overview.orderCount, href: '/toko/pesanan', icon: ShoppingBag }] as stat (stat.label)}
				<li class="min-w-0">
					<a
						href={stat.href}
						class="lift flex h-full flex-col gap-1 rounded-2xl bg-card p-2 text-card-foreground sm:flex-row sm:items-center sm:gap-3 sm:p-4"
					>
						<span
							class="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary sm:size-11"
							aria-hidden="true"
						>
							<stat.icon class="size-4 sm:size-5" />
						</span>
						<span class="min-w-0">
							<span class="block text-[0.7rem] text-muted-foreground sm:text-sm">{stat.label}</span>
							<span
								class="block text-[clamp(0.75rem,3.4vw,0.95rem)] font-extrabold break-words text-primary tabular-nums sm:text-xl"
							>
								{stat.value}
							</span>
						</span>
					</a>
				</li>
			{/each}
		</ul>
	</section>

	<section aria-labelledby="todo" class="mb-4 sm:mb-6">
		<div class="mb-2 sm:mb-3">
			<SectionTitle icon={BellRing} title="Perlu tindakan" id="todo" />
		</div>
		{#if actions.length}
			<ul class="grid grid-cols-1 gap-2 sm:grid-cols-2 sm:gap-3">
				{#each actions as action (action.code)}
					{const Icon = $derived(icons[action.code] ?? CircleAlert)}
					<li class="rise">
						<a
							href={links[action.code] ?? '/toko'}
							class="lift flex h-full min-h-16 items-center gap-3 rounded-2xl border border-gold/60 bg-linear-to-br from-warning/70 to-card p-3 sm:p-4"
						>
							<span
								class="flex size-10 shrink-0 items-center justify-center rounded-full bg-card text-warning-foreground shadow-sm"
								aria-hidden="true"
							>
								<Icon class="size-5" />
							</span>
							<span class="min-w-0 flex-1 text-sm font-semibold">{action.message}</span>
							{#if action.count}
								<span
									class="rounded-full bg-warning-foreground px-2.5 py-0.5 text-sm font-bold text-card"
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
			<p class="flex items-center gap-3 rounded-2xl border bg-card p-4 text-sm">
				<PartyPopper class="size-5 shrink-0 text-primary" aria-hidden="true" />
				{data.status === 'ditangguhkan'
					? 'Tidak ada pesanan berjalan yang perlu kamu urus.'
					: 'Semua beres. Tidak ada yang perlu kamu kerjakan sekarang.'}
			</p>
		{/if}
	</section>

	<section aria-labelledby="recent">
		<div class="mb-2 flex flex-wrap items-center justify-between gap-2 sm:mb-3">
			<SectionTitle icon={ShoppingBag} title="Pesanan terbaru" id="recent" />
			<Button variant="ghost" href="/toko/pengaturan">
				<Settings class="size-4" aria-hidden="true" />Pengaturan toko
			</Button>
		</div>
		{#if overview.orders.length}
			<ul class="flex flex-col gap-2">
				{#each overview.orders as order (order.id)}
					<li><OrderCard {order} /></li>
				{/each}
			</ul>
		{:else}
			<Empty
				title="Belum ada pesanan"
				description="Bagikan tautan tokomu supaya pembeli mampir."
				mascot="santriwati-think"
			/>
		{/if}
	</section>
{/if}
