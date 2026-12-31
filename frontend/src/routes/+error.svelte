<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { Button } from '#lib/components/ui/button/index.js';

	const notFound = $derived(page.status === 404);
</script>

<svelte:head>
	<title>{notFound ? 'Halaman tidak ditemukan' : 'Terjadi gangguan'} — Forbis</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto flex max-w-sm flex-col items-center gap-4 py-16 text-center">
	<p class="text-sm font-semibold text-muted-foreground">Kode {page.status}</p>
	<h1 class="text-2xl font-bold">
		{notFound ? 'Halaman tidak ditemukan' : 'Maaf, sedang ada gangguan'}
	</h1>
	<p class="text-muted-foreground">
		{notFound
			? 'Tautannya mungkin salah atau halamannya sudah dipindah.'
			: 'Coba lagi beberapa saat.'}
	</p>
	<Button href={resolve('/')}>Ke beranda</Button>
</div>
