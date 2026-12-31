<script lang="ts">
	import type { PageProps } from './$types';
	import { ArrowLeft, Banknote, Send } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Facts from '#lib/components/admin/Facts.svelte';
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
	import { resolve } from '$app/paths';
	import Section from '#lib/components/admin/Section.svelte';
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- admin and private file routes -->

<PageHeader title="Pencairan #{payout.id}" description={formatWib(payout.created_at)} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/pencairan')}>
			<ArrowLeft aria-hidden="true" /> Daftar pencairan
		</Button>
		<StatusBadge kind="payout" value={payout.status} />
	{/snippet}
</PageHeader>
<Notices {form} />

<div
	class={[
		'grid grid-cols-1 gap-3 xl:items-start',
		payout.status === 'diproses' && 'xl:grid-cols-[1fr_22rem]'
	]}
>
	<Section title="Tujuan transfer" icon={Banknote} class="border-t-4 border-t-primary">
		<p class="text-sm text-muted-foreground">Transfer sejumlah</p>
		<p class="mb-4 text-3xl font-extrabold break-words text-primary tabular-nums">
			{formatRupiah(payout.amount)}
		</p>
		<Facts
			items={[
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
	</Section>

	<div
		class="flex min-w-0 flex-col gap-2 empty:hidden xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
	>
		{#if payout.status === 'diproses'}
			<Section title="Sudah ditransfer?" icon={Send}>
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
			</Section>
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
</div>
