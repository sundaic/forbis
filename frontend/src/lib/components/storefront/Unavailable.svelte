<!-- K8: a link to something no longer on sale says so and leads back to the catalog. -->
<script lang="ts">
	import { PackageX } from '@lucide/svelte';
	import { page } from '$app/state';
	import Empty from '#lib/components/Empty.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let { title }: { title: string } = $props();

	const gone = $derived(page.status === 404);
</script>

<svelte:head>
	<title>{gone ? title : 'Terjadi gangguan'} — Forbis</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<h1 class="sr-only">{gone ? title : 'Terjadi gangguan'}</h1>
<Empty
	icon={PackageX}
	title={gone ? title : 'Halaman belum bisa dimuat'}
	description={gone
		? 'Mungkin sudah tidak tayang atau tautannya salah.'
		: 'Coba lagi beberapa saat.'}
>
	<Button href="/katalog" class="min-h-11 rounded-full px-5">Lihat katalog</Button>
</Empty>
