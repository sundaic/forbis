<script lang="ts">
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const hours = (status: string) => {
		const value = data.deadlines[status];
		return value ? ` Batasnya ${value} jam.` : '';
	};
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
	<PageHeader title="Cara belanja" description="Lima langkah dari memilih sampai diterima." />

	<ol class="flex flex-col gap-3">
		{#each steps as [title, text], index (title)}
			<li class="reveal flex gap-4 rounded-2xl border bg-card p-4 sm:p-6">
				<span
					class="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary font-bold text-primary-foreground"
					aria-hidden="true"
				>
					{index + 1}
				</span>
				<div>
					<h2 class="font-bold">{title}</h2>
					<p class="mt-1 text-muted-foreground">{text}</p>
				</div>
			</li>
		{/each}
	</ol>

	<section class="mt-6 rounded-2xl border bg-warning p-4 text-warning-foreground sm:p-6">
		<h2 class="font-bold">Ada masalah?</h2>
		<p class="mt-1">
			Ajukan komplain dari halaman pesanan <strong>sebelum</strong> pesanan selesai, sertakan foto.
		</p>
	</section>

	<div class="mt-6 flex flex-wrap gap-3">
		<Button href="/katalog" class="min-h-12 rounded-full px-6">Mulai belanja</Button>
		<Button href="/bantuan" variant="outline" class="min-h-12 rounded-full bg-card px-6">
			Pertanyaan umum
		</Button>
	</div>
</div>
