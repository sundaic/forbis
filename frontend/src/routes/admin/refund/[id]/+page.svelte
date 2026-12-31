<script lang="ts">
	import type { PageProps } from './$types';
	import { ArrowLeft, RotateCcw, Send } from '@lucide/svelte';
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

	const refund = $derived(data.refund);
	const faults = { seller: 'Penjual', platform: 'Forbis', duplicate: 'Bayar ganda' };
	import { resolve } from '$app/paths';
	import Section from '#lib/components/admin/Section.svelte';
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- admin and private file routes -->

<PageHeader title="Refund #{refund.id}" description={formatWib(refund.created_at)} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/refund')}>
			<ArrowLeft aria-hidden="true" /> Daftar refund
		</Button>
		<StatusBadge kind="refund" value={refund.status} />
	{/snippet}
</PageHeader>
<Notices {form} />

<div
	class={[
		'grid grid-cols-1 gap-3 xl:items-start',
		(refund.status === 'menunggu_data' || refund.status === 'diproses') &&
			'xl:grid-cols-[1fr_22rem]'
	]}
>
	<Section title="Tujuan refund" icon={RotateCcw} class="border-t-4 border-t-primary">
		<p class="mb-4 text-3xl font-extrabold break-words text-primary tabular-nums">
			{formatRupiah(refund.amount)}
		</p>
		<Facts
			items={[
				['Bank tujuan', refund.destination?.bank_name],
				['Nomor rekening', refund.destination?.account_number],
				['Atas nama', refund.destination?.account_holder],
				['Pihak bersalah', faults[refund.fault]],
				['Biaya transfer', formatRupiah(refund.bank_fee)],
				['Pembayaran', `#${refund.payment_id}`]
			]}
		/>
		<div class="mt-2 flex flex-wrap gap-x-4">
			<a
				href="/admin/pesanan/{refund.order_id}"
				class="inline-flex min-h-11 items-center underline"
			>
				Lihat pesanan #{refund.order_id}
			</a>
			{#if refund.proof_file_id}
				<a
					href="/berkas/{refund.proof_file_id}"
					class="inline-flex min-h-11 items-center underline"
				>
					Bukti transfer
				</a>
			{/if}
		</div>
	</Section>

	<div
		class="flex min-w-0 flex-col gap-2 empty:hidden xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
	>
		{#if refund.status === 'menunggu_data'}
			{#if refund.destination}
				<form method="post" action="?/process" {@attach enhance(busy)}>
					<Button type="submit" class="min-h-11 px-5">Proses refund ini</Button>
				</form>
			{:else}
				<p class="rounded-2xl border border-dashed p-4 text-muted-foreground">
					Menunggu pembeli mengisi rekening tujuan.
				</p>
			{/if}
		{:else if refund.status === 'diproses'}
			<Section title="Sudah ditransfer?" icon={Send}>
				<form
					method="post"
					action="?/sent"
					enctype="multipart/form-data"
					{@attach enhance(busy)}
					class="flex flex-col gap-3"
				>
					<Field
						name="bank_fee"
						label="Biaya transfer (Rp)"
						type="number"
						min="0"
						value="0"
						required
					/>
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
			<Fold title="Transfer gagal? Minta rekening baru">
				<form method="post" action="?/reopen" {@attach enhance(busy)} class="flex flex-col gap-3">
					<Field name="reason" label="Alasan" minlength={3} maxlength={300} required />
					<Button type="submit" variant="destructive" class="min-h-11 self-start px-5">
						Kembalikan ke pembeli
					</Button>
				</form>
			</Fold>
		{/if}
	</div>
</div>
