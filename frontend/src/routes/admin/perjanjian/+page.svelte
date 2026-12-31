<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { FileSignature } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader
	title="Perjanjian"
	description="Versi perjanjian kemitraan. Versi baru diterbitkan lewat CLI."
	noindex
/>

{#if data.versions.length}
	<RowList
		icon={FileSignature}
		rows={data.versions.map((version) => ({
			key: version.id,
			href: resolve('/admin/perjanjian/[id]', { id: String(version.id) }),
			title: `Versi ${version.version}`,
			details: [
				`Terbit ${formatWib(version.published_at)}`,
				`${version.seller_signed} mitra menandatangani`,
				`${version.countersigned} dibalas Forbis`
			]
		}))}
	/>
{:else}
	<Empty
		title="Belum ada perjanjian"
		description="Terbitkan versi pertama lewat CLI."
		mascot="ustadz-point"
	/>
{/if}
<Pagination meta={data.meta} />
