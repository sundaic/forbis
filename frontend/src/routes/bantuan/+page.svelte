<script lang="ts">
	import { ChevronDown, LifeBuoy } from '@lucide/svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Markdown from '#lib/components/storefront/Markdown.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const groups = [
		{
			title: 'Akun',
			items: [
				[
					'Bagaimana cara masuk?',
					'Masukkan surelmu, lalu ketik kode sekali pakai yang kami kirim. Tidak ada kata sandi. Jangan bagikan kode itu kepada siapa pun.'
				],
				[
					'Kode tidak masuk, bagaimana?',
					'Periksa folder spam, pastikan alamat surelnya benar, lalu minta kode baru setelah beberapa saat.'
				],
				[
					'Bisakah saya menghapus akun atau meminta data saya?',
					'Bisa, lewat menu Akun. Catatan transaksi tetap kami simpan selama yang diwajibkan hukum.'
				]
			]
		},
		{
			title: 'Belanja dan pembayaran',
			items: [
				[
					'Kenapa saya belum bisa membayar setelah memesan?',
					'Penjual perlu menetapkan harga final, ongkos kirim, dan cara serah dulu. Tombol bayar muncul setelah kamu menyetujui penawarannya.'
				],
				[
					'Sudah bayar tapi status belum berubah?',
					'Tekan cek status di halaman pembayaran. Kalau masih belum berubah, buat tiket dan sertakan bukti bayar. Jangan bayar dua kali.'
				],
				[
					'Bagaimana kalau barang tidak sesuai?',
					'Ajukan komplain dari halaman pesanan sebelum pesanan selesai, sertakan foto. Pengembalian dana paling lambat 7 hari kerja setelah disetujui dan data rekening lengkap.'
				]
			]
		},
		{
			title: 'Jualan',
			items: [
				[
					'Siapa yang bisa jadi mitra?',
					'Alumni pesantren yang punya usaha halal. Daftar, lengkapi verifikasi, lalu tanda tangani perjanjian mitra.'
				],
				[
					'Kapan uang penjualan cair?',
					'Setelah pesanan selesai, dana tercatat sebagai saldo dan dikirim ke rekening usahamu. Riwayatnya ada di menu Saldo.'
				]
			]
		}
	];
</script>

<svelte:head>
	<meta name="description" content="Pertanyaan umum dan kontak bantuan Forbis." />
</svelte:head>

<div class="mx-auto max-w-3xl">
	<PageHeader title="Bantuan" description="Cari jawabannya di sini, atau hubungi kami." />

	{#each groups as group (group.title)}
		<section class="mb-6">
			<h2 class="mb-2 text-lg font-bold">{group.title}</h2>
			<div class="divide-y rounded-2xl border bg-card">
				{#each group.items as [question, answer] (question)}
					<details class="group">
						<summary
							class="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 font-semibold"
						>
							{question}
							<ChevronDown
								class="size-4 shrink-0 transition group-open:rotate-180"
								aria-hidden="true"
							/>
						</summary>
						<p class="px-4 pb-4 text-muted-foreground">{answer}</p>
					</details>
				{/each}
			</div>
		</section>
	{/each}

	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<h2 class="flex items-center gap-2 text-lg font-bold">
			<LifeBuoy class="size-5 text-primary" aria-hidden="true" />
			Masih butuh bantuan?
		</h2>
		<p class="mt-1 text-muted-foreground">
			Buat tiket supaya keluhanmu tercatat dan bisa dipantau.
		</p>
		<div class="mt-4 flex flex-wrap gap-2">
			<Button href="/tiket/baru" class="min-h-11 rounded-full px-5">Buat tiket</Button>
			<Button href="/tiket" variant="outline" class="min-h-11 rounded-full px-5">Tiket saya</Button>
		</div>
		{#if data.contacts.length}
			<div class="mt-5 border-t pt-4 text-sm">
				<Markdown blocks={data.contacts} />
			</div>
		{/if}
	</section>
</div>
