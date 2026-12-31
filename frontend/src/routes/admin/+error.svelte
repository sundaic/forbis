<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { SearchX, ShieldAlert, TriangleAlert } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	const view = $derived(
		page.status === 403
			? {
					icon: ShieldAlert,
					title: 'Kamu tidak punya akses ke halaman ini',
					description: 'Peran akunmu tidak mencakup menu ini. Minta superadmin bila memang perlu.'
				}
			: page.status === 404
				? {
						icon: SearchX,
						title: 'Data tidak ditemukan',
						description: 'Mungkin sudah dihapus atau tautannya keliru.'
					}
				: {
						icon: TriangleAlert,
						title: 'Halaman gagal dimuat',
						description: page.error?.message ?? 'Coba lagi beberapa saat.'
					}
	);
</script>

<svelte:head><title>Kode {page.status} — Forbis</title></svelte:head>

<h1 class="sr-only">{view.title}</h1>
<Empty title={view.title} description={view.description} icon={view.icon}>
	<Button href={resolve('/admin')} class="min-h-11 px-4">Ke dasbor admin</Button>
</Empty>
