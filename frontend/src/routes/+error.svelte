<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	const notFound = $derived(page.status === 404);
</script>

<svelte:head>
	<title>{notFound ? 'Halaman tidak ditemukan' : 'Terjadi gangguan'} — Forbis</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div
	class="mx-auto my-4 flex max-w-lg flex-col items-center gap-3 rounded-3xl border bg-linear-to-b from-card to-secondary/60 px-5 py-8 text-center shadow-sm sm:my-12 sm:py-12"
>
	<Mascot pose="santri-think" class="pop-in size-36 sm:size-48" />
	<p class="rounded-full bg-primary/10 px-4 py-1 text-sm font-bold text-primary">
		Kode {page.status}
	</p>
	<h1 class="text-2xl font-extrabold">
		{notFound ? 'Halaman tidak ditemukan' : 'Maaf, sedang ada gangguan'}
	</h1>
	<p class="text-muted-foreground">
		{notFound
			? 'Tautannya mungkin salah atau halamannya sudah dipindah.'
			: 'Coba lagi beberapa saat.'}
	</p>
	<div class="mt-2 flex flex-wrap justify-center gap-2">
		<Button href={resolve('/')} class="min-h-11 rounded-full px-6">Ke beranda</Button>
		{#if notFound}
			<Button href="/katalog" variant="outline" class="min-h-11 rounded-full bg-card px-6">
				Lihat katalog
			</Button>
		{:else}
			<Button
				href={page.url.href}
				data-sveltekit-reload
				variant="outline"
				class="min-h-11 rounded-full bg-card px-6"
			>
				Coba lagi
			</Button>
		{/if}
	</div>
</div>
