<script lang="ts">
	import { Undo2 } from '@lucide/svelte';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import RefundCard from '#lib/components/buyer/RefundCard.svelte';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import type { FormState } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const success = $derived(form && 'success' in form ? form.success : undefined);
	const failure = $derived(form && 'message' in form ? (form as FormState) : undefined);
</script>

<BackLink href="/pesanan/{data.order.id}" label="Kembali ke pesanan" />
<PageHeader title="Pengembalian dana" description="Pesanan #{data.order.id}" noindex />

<div class="mx-auto max-w-2xl space-y-4">
	<FormMessage message={success} success />
	<FormMessage message={failure?.message} />

	{#each data.refunds as refund (refund.id)}
		<RefundCard {refund} form={failure} />
	{:else}
		<Empty
			title="Tidak ada pengembalian dana"
			description="Pesanan ini tidak punya dana yang perlu dikembalikan."
			icon={Undo2}
		/>
	{/each}
</div>
