<script lang="ts">
	import type { PageProps } from './$types';
	import LedgerList from '#lib/components/admin-money/LedgerList.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Buku besar" description="Semua pergerakan uang, tidak bisa diubah." noindex />
<LedgerList page={data} empty="Belum ada catatan" />
