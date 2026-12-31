<script lang="ts">
	import { ChevronDown, LifeBuoy, ShoppingBag, Store, UserRound } from '@lucide/svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Markdown from '#lib/components/storefront/Markdown.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const groups = [
		{
			id: 'akun',
			icon: UserRound,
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
			id: 'belanja',
			icon: ShoppingBag,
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
			id: 'jualan',
			icon: Store,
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
	<PageHeader
		title="Bantuan"
		description="Cari jawabannya di sini, atau hubungi kami."
		mascot="santriwati-think"
	/>

	<nav aria-label="Topik bantuan" class="mb-4 sm:mb-8">
		<ul class="grid grid-cols-3 gap-2 sm:gap-3">
			{#each groups as group (group.id)}
				<li>
					<a
						href="#{group.id}"
						class="lift flex h-full flex-col items-center gap-1 rounded-2xl border bg-card p-2 text-center text-xs font-bold sm:p-4 sm:text-sm"
					>
						<span class="rounded-full bg-primary/10 p-2 text-primary sm:p-3" aria-hidden="true">
							<group.icon class="size-5" />
						</span>
						{group.title}
					</a>
				</li>
			{/each}
		</ul>
	</nav>

	{#each groups as group (group.id)}
		<section id={group.id} class="mb-5 sm:mb-8">
			<h2 class="title-accent mb-2 text-lg font-bold">{group.title}</h2>
			<div class="flex flex-col gap-2">
				{#each group.items as [question, answer] (question)}
					<details class="group rounded-2xl border bg-card shadow-sm open:border-primary/40">
						<summary
							class="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 font-semibold"
						>
							{question}
							<span class="shrink-0 rounded-full bg-primary/10 p-1.5 text-primary">
								<ChevronDown class="size-4 transition group-open:rotate-180" aria-hidden="true" />
							</span>
						</summary>
						<p class="px-4 pb-4 text-muted-foreground">{answer}</p>
					</details>
				{/each}
			</div>
		</section>
	{/each}

	<section class="pattern-stars panel-brand overflow-hidden rounded-2xl p-3 sm:rounded-3xl sm:p-5">
		<div class="flex items-center gap-3">
			<div class="min-w-0 flex-1">
				<h2 class="flex items-center gap-2 text-lg font-bold">
					<LifeBuoy class="size-5 shrink-0" aria-hidden="true" />
					Masih butuh bantuan?
				</h2>
				<p class="mt-1 text-sm text-primary-foreground/85 sm:text-base">
					Buat tiket supaya keluhanmu tercatat dan bisa dipantau.
				</p>
			</div>
			<Mascot pose="ustadz-wave" class="size-20 sm:size-32" />
		</div>
		<div class="mt-3 rounded-xl bg-card p-3 text-card-foreground sm:rounded-2xl sm:p-5">
			<div class="flex flex-wrap gap-2">
				<Button href="/tiket/baru" class="min-h-11 rounded-full px-5">Buat tiket</Button>
				<Button href="/tiket" variant="outline" class="min-h-11 rounded-full px-5">
					Tiket saya
				</Button>
			</div>
			{#if data.contacts.length}
				<div class="mt-4 border-t pt-4 text-sm">
					<Markdown blocks={data.contacts} />
				</div>
			{/if}
		</div>
	</section>
</div>
