<script lang="ts">
	import LegalPage from '#lib/components/storefront/LegalPage.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<LegalPage title="Syarat & ketentuan" version={data.version} blocks={data.blocks} />
