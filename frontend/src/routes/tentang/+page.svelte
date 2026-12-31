<script lang="ts">
	import { BadgeCheck, HandHeart, ScrollText, ShieldCheck } from '@lucide/svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import type { Pose } from '#lib/mascot/poses.js';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const cast: Pose[] = [
		'koki-wave',
		'penjahit-wave',
		'ibu-wave',
		'santriwati-cheer',
		'santri-wave',
		'ustadz-wave',
		'kurir-carry',
		'guru-read',
		'desainer-point',
		'pengrajin-cheer',
		'nenek-wave',
		'anak-dance',
		'annisa-cheer'
	];

	const values = $derived([
		{
			icon: BadgeCheck,
			mascot: 'guru-read' as Pose,
			title: 'Penjual diperiksa',
			text: 'Identitas dan asal pesantren mitra ditinjau sebelum tokonya tayang, dan setiap mitra menandatangani perjanjian.'
		},
		{
			icon: ScrollText,
			mascot: 'ustadz-point' as Pose,
			title: 'Akad jelas',
			text: 'Barang siap memakai jual beli, barang pesanan memakai salam atau istishna’, jasa memakai ijarah. Ringkasannya tampil sebelum kamu membayar.'
		},
		{
			icon: ShieldCheck,
			mascot: 'kurir-carry' as Pose,
			title: 'Pembayaran terjaga',
			text: 'Uang diterima Forbis sebagai kuasa penjual dan diteruskan setelah pesanan selesai. Ada jalur komplain dan pengembalian dana.'
		},
		{
			icon: HandHeart,
			mascot: 'nenek-wave' as Pose,
			title: `Infaq ${data.ratePercent}%`,
			text: 'Atas komitmen penjual, sebagian nilai setiap pesanan selesai disalurkan sebagai infaq dan dilaporkan terbuka.'
		}
	]);
</script>

<svelte:head>
	<meta name="description" content="Forbis adalah pasar usaha milik alumni pesantren." />
</svelte:head>

<PageHeader title="Tentang Forbis" description="Pasar usaha milik alumni pesantren." />

<section class="panel-brand pattern-stars overflow-hidden rounded-2xl sm:rounded-3xl">
	<div class="rise p-4 pb-2 text-center sm:p-10 sm:pb-4">
		<h2 class="mx-auto max-w-2xl text-xl font-extrabold sm:text-3xl">
			Saling menghidupi sesama santri, dengan cara yang amanah.
		</h2>
		<p class="mx-auto mt-2 max-w-2xl text-sm text-primary-foreground/85 sm:mt-3 sm:text-base">
			Forbis mempertemukan pembeli dengan usaha alumni pesantren: dari makanan, busana, sampai jasa.
			Kamu tahu siapa penjualnya, apa akadnya, dan ke mana infaqnya.
		</p>
	</div>
	<div class="mx-auto flex max-w-3xl flex-wrap items-end justify-center pb-1">
		{#each cast as pose (pose)}
			<Mascot {pose} class="pop-in aspect-square h-auto w-1/5 sm:w-[14.28%]" />
		{/each}
	</div>
</section>

<ul class="mt-4 flex flex-col gap-3 sm:mt-8 sm:gap-5">
	{#each values as item, index (item.title)}
		<li
			class={[
				'reveal flex items-center gap-3 rounded-2xl border bg-card p-4 shadow-sm sm:gap-8 sm:rounded-3xl sm:p-6',
				index % 2 && 'flex-row-reverse'
			]}
		>
			<div class="shrink-0 rounded-full bg-secondary/70">
				<Mascot pose={item.mascot} class="size-20 sm:size-40" />
			</div>
			<div class="min-w-0 flex-1">
				<span class="inline-flex rounded-full bg-primary/10 p-2 text-primary sm:p-3">
					<item.icon class="size-5 sm:size-6" aria-hidden="true" />
				</span>
				<h2 class="mt-2 text-base font-bold sm:text-xl">{item.title}</h2>
				<p class="mt-1 text-sm text-muted-foreground sm:text-base">{item.text}</p>
			</div>
		</li>
	{/each}
</ul>

<div class="mt-6 flex flex-wrap justify-center gap-3 sm:mt-8">
	<Button href="/katalog" class="min-h-12 rounded-full px-6">Lihat katalog</Button>
	<Button href="/toko/daftar" variant="outline" class="min-h-12 rounded-full bg-card px-6">
		Daftar jadi mitra
	</Button>
	<Button href="/infaq" variant="ghost" class="min-h-12 rounded-full px-6">Laporan infaq</Button>
</div>
