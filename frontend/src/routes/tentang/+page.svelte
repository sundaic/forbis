<script lang="ts">
	import { BadgeCheck, HandHeart, ScrollText, ShieldCheck } from '@lucide/svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const values = $derived([
		{
			icon: BadgeCheck,
			title: 'Penjual diperiksa',
			text: 'Identitas dan asal pesantren mitra ditinjau sebelum tokonya tayang, dan setiap mitra menandatangani perjanjian.'
		},
		{
			icon: ScrollText,
			title: 'Akad jelas',
			text: 'Barang siap memakai jual beli, barang pesanan memakai salam atau istishna’, jasa memakai ijarah. Ringkasannya tampil sebelum kamu membayar.'
		},
		{
			icon: ShieldCheck,
			title: 'Pembayaran terjaga',
			text: 'Uang diterima Forbis sebagai kuasa penjual dan diteruskan setelah pesanan selesai. Ada jalur komplain dan pengembalian dana.'
		},
		{
			icon: HandHeart,
			title: `Infaq ${data.ratePercent}%`,
			text: 'Atas komitmen penjual, sebagian nilai setiap pesanan selesai disalurkan sebagai infaq dan dilaporkan terbuka.'
		}
	]);
</script>

<svelte:head>
	<meta name="description" content="Forbis adalah pasar usaha milik alumni pesantren." />
</svelte:head>

<PageHeader title="Tentang Forbis" description="Pasar usaha milik alumni pesantren." />

<section class="pattern-stars rounded-2xl bg-primary p-6 text-primary-foreground sm:p-10">
	<h2 class="max-w-2xl text-2xl font-bold">
		Saling menghidupi sesama santri, dengan cara yang amanah.
	</h2>
	<p class="mt-3 max-w-2xl">
		Forbis mempertemukan pembeli dengan usaha alumni pesantren: dari makanan, busana, sampai jasa.
		Kamu tahu siapa penjualnya, apa akadnya, dan ke mana infaqnya.
	</p>
</section>

<ul class="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
	{#each values as item (item.title)}
		<li class="reveal rounded-2xl border bg-card p-5 sm:p-6">
			<span class="inline-flex rounded-full bg-primary/10 p-3 text-primary">
				<item.icon class="size-6" aria-hidden="true" />
			</span>
			<h2 class="mt-3 text-lg font-bold">{item.title}</h2>
			<p class="mt-1 text-muted-foreground">{item.text}</p>
		</li>
	{/each}
</ul>

<div class="mt-8 flex flex-wrap gap-3">
	<Button href="/katalog" class="min-h-12 rounded-full px-6">Lihat katalog</Button>
	<Button href="/toko/daftar" variant="outline" class="min-h-12 rounded-full bg-card px-6">
		Daftar jadi mitra
	</Button>
	<Button href="/infaq" variant="ghost" class="min-h-12 rounded-full px-6">Laporan infaq</Button>
</div>
