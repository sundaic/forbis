<script lang="ts">
	import { TriangleAlert } from '@lucide/svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import type { Pose } from '#lib/mascot/poses.js';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const hours = (status: string) => {
		const value = data.deadlines[status];
		return value ? ` Batasnya ${value} jam.` : '';
	};
	const guides: Pose[] = [
		'annisa-cheer',
		'santri-point',
		'penjahit-wave',
		'koki-wave',
		'kurir-carry'
	];
	const steps = $derived([
		[
			'Pilih produk',
			'Cari di katalog, masukkan ke keranjang. Melihat-lihat tidak perlu akun. Setiap toko dipesan terpisah.'
		],
		[
			'Kirim pesanan',
			`Masuk dengan surel (kami kirim kode, tanpa kata sandi), isi alamat atau cara serah, lalu kirim. Penjual diberi waktu untuk menanggapi.${hours('diajukan')}`
		],
		[
			'Setujui penawaran',
			`Penjual menetapkan harga final, ongkos kirim, dan cara serah. Periksa dulu sebelum setuju.${hours('ditawarkan')}`
		],
		[
			'Bayar dengan QRIS',
			`Bayar tepat sesuai nominal yang tampil. Jangan membayar di luar Forbis karena tidak kami lindungi.${hours('menunggu_bayar')}`
		],
		[
			'Terima dan konfirmasi',
			`Konfirmasi setelah barang atau jasa sesuai. Tanpa konfirmasi atau komplain, pesanan selesai otomatis ${data.courierDays} hari (kurir) atau ${data.otherDays} hari (lainnya) setelah ditandai dikirim.`
		]
	]);
</script>

<svelte:head>
	<meta name="description" content="Langkah memesan, membayar, dan menerima pesanan di Forbis." />
</svelte:head>

<div class="mx-auto max-w-3xl">
	<PageHeader
		title="Cara belanja"
		description="Lima langkah dari memilih sampai diterima."
		mascot="nenek-wave"
	/>

	<ol class="flex flex-col gap-3 sm:gap-4">
		{#each steps as [title, text], index (title)}
			<li
				class="reveal relative flex gap-3 overflow-hidden rounded-2xl border bg-card p-3 shadow-sm sm:items-center sm:gap-5 sm:rounded-3xl sm:p-6"
			>
				<span class="absolute inset-y-0 left-0 w-1.5 bg-primary" aria-hidden="true"></span>
				<div class="flex shrink-0 flex-col items-center gap-1 pl-1">
					<span
						class="flex size-8 items-center justify-center rounded-full bg-gold font-extrabold text-foreground sm:size-10"
						aria-hidden="true"
					>
						{index + 1}
					</span>
					<Mascot pose={guides[index]} class="size-14 sm:hidden" />
				</div>
				<div class="min-w-0 flex-1">
					<h2 class="font-bold sm:text-lg">{title}</h2>
					<p class="mt-1 text-sm text-muted-foreground sm:text-base">{text}</p>
				</div>
				<div class="hidden shrink-0 rounded-full bg-secondary/70 sm:block">
					<Mascot pose={guides[index]} class="size-32" />
				</div>
			</li>
		{/each}
	</ol>

	<section
		class="mt-6 flex items-start gap-3 rounded-2xl border bg-warning p-4 text-warning-foreground sm:p-6"
	>
		<TriangleAlert class="mt-0.5 size-5 shrink-0" aria-hidden="true" />
		<div>
			<h2 class="font-bold">Ada masalah?</h2>
			<p class="mt-1">
				Ajukan komplain dari halaman pesanan <strong>sebelum</strong> pesanan selesai, sertakan foto.
			</p>
		</div>
	</section>

	<div class="mt-6 flex flex-wrap gap-3">
		<Button href="/katalog" class="min-h-12 rounded-full px-6">Mulai belanja</Button>
		<Button href="/bantuan" variant="outline" class="min-h-12 rounded-full bg-card px-6">
			Pertanyaan umum
		</Button>
	</div>
</div>
