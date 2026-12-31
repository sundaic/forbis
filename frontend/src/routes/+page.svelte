<script lang="ts">
	import { ArrowRight, BadgeCheck, HandHeart, MapPin, ScrollText, Store } from '@lucide/svelte';
	import { page } from '$app/state';
	import Empty from '#lib/components/Empty.svelte';
	import PasarSantri from '#lib/components/PasarSantri.svelte';
	import ProductCard from '#lib/components/ProductCard.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const description =
		'Belanja produk dan jasa dari usaha alumni pesantren, dengan akad yang jelas.';
	const artwork = ['makanan', 'fashion', 'jasa', 'pendidikan', 'lainnya'];
	const promises = [
		{
			icon: BadgeCheck,
			title: 'Penjual terverifikasi',
			text: 'Identitas dan status alumni diperiksa.'
		},
		{ icon: ScrollText, title: 'Akad jelas', text: 'Harga dan ongkir pasti sebelum kamu bayar.' },
		{ icon: HandHeart, title: '5% untuk infaq', text: 'Dari tiap penjualan, dilaporkan terbuka.' }
	];
	const banners = [
		{
			href: '/toko/daftar',
			image: '/img/banner-mitra.webp',
			title: 'Punya usaha? Jualan di sini',
			action: 'Daftar jadi mitra'
		},
		{
			href: '/infaq',
			image: '/img/banner-infaq.webp',
			title: 'Ke mana infaqmu disalurkan',
			action: 'Lihat laporan infaq'
		}
	];
</script>

<svelte:head>
	<title>Forbis — pasar usaha alumni pesantren</title>
	<meta name="description" content={description} />
	<meta property="og:title" content="Forbis — pasar usaha alumni pesantren" />
	<meta property="og:description" content={description} />
	<meta property="og:type" content="website" />
	<link rel="canonical" href={`${page.url.origin}/`} />
</svelte:head>

<!-- Paths below belong to the route contract in docs/frontend.md. -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<section class="panel-brand pattern-stars relative overflow-hidden rounded-2xl sm:rounded-3xl">
	<div class="grid grid-cols-1 items-center lg:grid-cols-[2fr_3fr]">
		<div class="rise relative z-10 p-4 pb-0 sm:p-10 sm:pb-0 lg:pr-2 lg:pb-10">
			<p
				class="inline-block rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-[#f5e6b3] sm:text-sm"
			>
				Assalamu'alaikum, saya Kang Forbi
			</p>
			<h1
				class="mt-2 text-[clamp(1.5rem,0.9rem+2.8vw,3rem)] leading-[1.1] font-extrabold tracking-tight"
			>
				Belanja berkah dari usaha alumni pesantren
			</h1>
			<p class="mt-3 hidden max-w-md text-primary-foreground/85 sm:block">
				Ketuk lapak di pasar untuk melihat isinya. Harga dan akadnya jelas sebelum kamu bayar.
			</p>
			<div class="mt-3 flex flex-wrap gap-2 sm:mt-5 sm:gap-3">
				<a
					href="/katalog"
					class="flex min-h-10 items-center gap-2 rounded-full bg-gold px-4 text-sm font-bold text-foreground shadow-lg shadow-black/20 transition hover:brightness-110 active:scale-95 sm:min-h-12 sm:px-6 sm:text-base"
				>
					Mulai belanja
					<ArrowRight class="size-4" aria-hidden="true" />
				</a>
				<a
					href="/toko/daftar"
					class="flex min-h-10 items-center gap-2 rounded-full border border-white/40 px-4 text-sm font-semibold transition hover:bg-white/10 active:scale-95 sm:min-h-12 sm:px-6 sm:text-base"
				>
					<Store class="size-4" aria-hidden="true" />
					Buka toko
				</a>
			</div>
		</div>
		<div class="h-60 sm:h-96 lg:h-[30rem]">
			<PasarSantri categories={data.categories} />
		</div>
	</div>
</section>

<ul class="mt-2 grid grid-cols-3 gap-2 sm:mt-4 sm:gap-3">
	{#each promises as item (item.title)}
		<li
			class="lift flex flex-col items-center gap-1 rounded-xl border bg-card p-2 text-center sm:flex-row sm:gap-3 sm:rounded-2xl sm:p-4 sm:text-left"
		>
			<span class="rounded-full bg-primary/10 p-1.5 text-primary sm:p-2.5">
				<item.icon class="size-4 sm:size-5" aria-hidden="true" />
			</span>
			<span>
				<span class="block text-[0.7rem] leading-tight font-bold sm:text-sm">{item.title}</span>
				<span class="hidden text-xs text-muted-foreground sm:block">{item.text}</span>
			</span>
		</li>
	{/each}
</ul>

{#if data.categories.length}
	<section aria-labelledby="judul-kategori" class="reveal mt-5 sm:mt-10">
		<h2 id="judul-kategori" class="mb-2 text-base font-bold sm:mb-4 sm:text-xl">Kategori</h2>
		<ul
			class="flex [scrollbar-width:none] gap-2 overflow-x-auto pb-1 sm:grid sm:grid-cols-5 sm:gap-3"
		>
			{#each data.categories as category (category.id)}
				<li class="w-[calc((100%-2rem)/5)] min-w-13 shrink-0 sm:w-auto">
					<a
						href={`/katalog?category=${category.slug}`}
						class="lift group flex flex-col items-center gap-1 rounded-2xl p-1 text-[0.7rem] font-semibold sm:gap-2 sm:text-sm"
					>
						<img
							src={`/img/category-${artwork.includes(category.slug) ? category.slug : 'lainnya'}.webp`}
							alt=""
							width="400"
							height="400"
							loading="lazy"
							class="aspect-square w-full max-w-36 rounded-full border-2 border-card object-cover shadow-md transition duration-300 group-hover:scale-105 group-hover:shadow-xl sm:border-4"
						/>
						{category.name}
					</a>
				</li>
			{/each}
		</ul>
	</section>
{/if}

<section aria-labelledby="judul-terbaru" class="@container mt-5 sm:mt-10">
	<div class="mb-2 flex items-center justify-between gap-3 sm:mb-4">
		<h2 id="judul-terbaru" class="text-base font-bold sm:text-xl">Produk terbaru</h2>
		<a href="/katalog" class="flex min-h-11 items-center gap-1 text-sm font-semibold text-primary">
			Lihat semua
			<ArrowRight class="size-4" aria-hidden="true" />
		</a>
	</div>
	{#if data.products === null}
		<Empty title="Katalog belum bisa dimuat" description="Periksa koneksi, lalu muat ulang.">
			<a href="/" data-sveltekit-reload class="font-semibold text-primary underline">Coba lagi</a>
		</Empty>
	{:else if data.products.length === 0}
		<Empty title="Belum ada produk" description="Produk dari mitra akan tampil di sini." />
	{:else}
		<ul
			class="grid grid-cols-2 gap-2 sm:gap-3 @xl:grid-cols-3 @4xl:grid-cols-4 @[75rem]:grid-cols-5"
		>
			{#each data.products as product (product.id)}
				<li class="reveal"><ProductCard {product} /></li>
			{/each}
		</ul>
	{/if}
</section>

{#if data.businesses.length}
	<section aria-labelledby="judul-toko" class="reveal mt-5 sm:mt-10">
		<h2 id="judul-toko" class="mb-2 text-base font-bold sm:mb-4 sm:text-xl">Toko alumni</h2>
		<ul class="grid grid-cols-2 gap-2 sm:gap-3 lg:grid-cols-4">
			{#each data.businesses as shop (shop.slug)}
				<li>
					<a
						href={`/usaha/${shop.slug}`}
						class="lift flex h-full items-center gap-2 rounded-xl border bg-card p-2 text-xs sm:gap-3 sm:rounded-2xl sm:p-4 sm:text-base"
					>
						{#if shop.logo_url}
							<img
								src={shop.logo_url}
								alt=""
								width="56"
								height="56"
								loading="lazy"
								class="size-9 shrink-0 rounded-full object-cover sm:size-14"
							/>
						{:else}
							<span
								class="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-lg font-bold text-primary sm:size-14"
								aria-hidden="true"
							>
								{shop.name.slice(0, 1)}
							</span>
						{/if}
						<span class="min-w-0">
							<span class="block truncate font-bold">{shop.name}</span>
							{#if shop.city}
								<span class="flex items-center gap-1 text-xs text-muted-foreground">
									<MapPin class="size-3.5" aria-hidden="true" />
									{shop.city}
								</span>
							{/if}
						</span>
					</a>
				</li>
			{/each}
		</ul>
	</section>
{/if}

<ul class="mt-5 grid grid-cols-2 gap-2 sm:mt-10 sm:gap-4">
	{#each banners as banner (banner.href)}
		<li class="reveal">
			<a
				href={banner.href}
				class="lift group relative flex min-h-28 items-end overflow-hidden rounded-2xl bg-primary sm:min-h-52 sm:rounded-3xl"
			>
				<img
					src={banner.image}
					alt=""
					width="1200"
					height="800"
					loading="lazy"
					class="absolute inset-0 size-full object-cover transition duration-500 group-hover:scale-105"
				/>
				<span class="absolute inset-0 bg-linear-to-t from-black/80 via-black/35 to-transparent"
				></span>
				<span class="relative p-2.5 text-white sm:p-6">
					<span class="block text-xs leading-tight font-bold sm:text-xl">{banner.title}</span>
					<span
						class="mt-1 flex items-center gap-1 text-[0.7rem] font-semibold text-[#f5e6b3] sm:text-sm"
					>
						{banner.action}
						<ArrowRight class="size-4" aria-hidden="true" />
					</span>
				</span>
			</a>
		</li>
	{/each}
</ul>
