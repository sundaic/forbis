<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Facts from '#lib/components/admin-money/Facts.svelte';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const payout = $derived(data.payout);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- admin and private file routes -->

<PageHeader title="Pencairan #{payout.id}" description={formatWib(payout.created_at)} noindex>
	{#snippet actions()}<StatusBadge kind="payout" value={payout.status} />{/snippet}
</PageHeader>
<Notices {form} />

<div class="flex flex-col gap-4">
	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<p class="text-sm text-muted-foreground">Transfer sejumlah</p>
		<p class="mb-4 text-3xl font-bold tabular-nums">{formatRupiah(payout.amount)}</p>
		<Facts
			rows={[
				['Bank', payout.bank_snapshot.bank_name],
				['Nomor rekening', payout.bank_snapshot.bank_account],
				['Atas nama', payout.bank_snapshot.bank_holder],
				['Usaha', `#${payout.business_id}`],
				['Biaya transfer', formatRupiah(payout.bank_fee)],
				['Alasan gagal', payout.failure_reason]
			]}
		/>
		{#if payout.proof_file_id}
			<a
				href="/berkas/{payout.proof_file_id}"
				class="mt-2 inline-flex min-h-11 items-center underline"
			>
				Bukti transfer
			</a>
		{/if}
	</section>

	{#if payout.status === 'diproses'}
		<section class="rounded-2xl border bg-card p-4 sm:p-6" aria-labelledby="sent">
			<h2 id="sent" class="mb-3 font-bold">Sudah ditransfer?</h2>
			<form
				method="post"
				action="?/sent"
				enctype="multipart/form-data"
				{@attach enhance(busy)}
				class="flex flex-col gap-3"
			>
				<Field
					name="proof"
					label="Bukti transfer"
					type="file"
					accept="image/*,application/pdf"
					required
				/>
				<Button type="submit" class="min-h-11 self-start px-5">Lanjut periksa</Button>
			</form>
		</section>
		<Fold title="Transfer gagal">
			<form method="post" action="?/fail" {@attach enhance(busy)} class="flex flex-col gap-3">
				<Field name="reason" label="Alasan" minlength={3} maxlength={300} required />
				<Button type="submit" variant="destructive" class="min-h-11 self-start px-5">
					Lanjut periksa
				</Button>
			</form>
		</Fold>
	{/if}
</div>
