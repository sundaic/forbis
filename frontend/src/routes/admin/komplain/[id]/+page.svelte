<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Facts from '#lib/components/admin-money/Facts.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';

	let { data, form }: PageProps = $props();

	const dispute = $derived(data.dispute);
	const seller = $derived(dispute.business_name ?? `Usaha #${dispute.business_id}`);
	const RESOLUTIONS: Record<string, string> = {
		refund: 'Refund ke pembeli',
		lanjut: 'Pesanan dilanjutkan'
	};
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- admin and private file routes -->

<PageHeader title="Komplain #{dispute.id}" description={formatWib(dispute.created_at)} noindex>
	{#snippet actions()}<StatusBadge kind="dispute" value={dispute.status} />{/snippet}
</PageHeader>
<Notices {form} />

<div class="flex flex-col gap-4">
	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<p class="mb-4 break-words whitespace-pre-line">{dispute.reason}</p>
		<Facts
			rows={[
				['Dibuka oleh', dispute.opened_by_role],
				['Pembeli', dispute.buyer_name],
				['Penjual', seller],
				['Status sebelum komplain', statusLabel('order', dispute.status_before).label],
				['Dibayar', dispute.paid_amount == null ? '-' : formatRupiah(dispute.paid_amount)],
				['Ongkir', formatRupiah(dispute.shipping_cost)],
				['Pelacakan', dispute.tracking_note],
				['Barang', dispute.items.map((item) => `${item.qty} × ${item.name}`).join(', ')],
				['Keputusan', dispute.resolution && (RESOLUTIONS[dispute.resolution] ?? dispute.resolution)]
			]}
		/>
		<a
			href="/admin/pesanan/{dispute.order_id}"
			class="mt-2 inline-flex min-h-11 items-center underline"
		>
			Lihat pesanan #{dispute.order_id}
		</a>
	</section>

	<section class="rounded-2xl border bg-card p-4 sm:p-6" aria-labelledby="messages">
		<h2 id="messages" class="mb-3 font-bold">Percakapan</h2>
		<ul class="flex flex-col gap-3">
			{#each dispute.messages as message (message.id)}
				<li class="rounded-xl bg-muted p-3">
					<p class="text-sm font-semibold capitalize">
						{message.author_role}
						<span class="font-normal text-muted-foreground">· {formatWib(message.created_at)}</span>
					</p>
					<p class="break-words whitespace-pre-line">{message.body}</p>
					{#if message.file_id}
						<a href="/berkas/{message.file_id}" class="inline-flex min-h-11 items-center underline">
							Lihat lampiran
						</a>
					{/if}
				</li>
			{:else}
				<li class="text-muted-foreground">Belum ada pesan.</li>
			{/each}
		</ul>
	</section>

	{#if dispute.status === 'terbuka'}
		<section class="rounded-2xl border bg-card p-4 sm:p-6" aria-labelledby="decide">
			<h2 id="decide" class="mb-3 font-bold">Keputusan</h2>
			<form method="post" action="?/decide" {@attach enhance(busy)} class="flex flex-col gap-3">
				<input type="hidden" name="paid" value={dispute.paid_amount ?? 0} />
				<input type="hidden" name="buyer" value={dispute.buyer_name} />
				<input type="hidden" name="seller" value={seller} />
				<Field
					name="resolution"
					label="Hasil"
					required
					options={[
						{ value: 'lanjut', label: 'Lanjutkan pesanan' },
						{ value: 'refund', label: 'Refund ke pembeli' }
					]}
				/>
				<Field
					name="fault"
					label="Pihak bersalah (hanya untuk refund)"
					options={[
						{ value: '', label: 'Tidak ada' },
						{ value: 'seller', label: 'Penjual' },
						{ value: 'platform', label: 'Forbis' }
					]}
				/>
				<Field
					name="reason"
					label="Alasan (dikirim ke kedua pihak)"
					multiline
					rows={3}
					minlength={3}
					maxlength={500}
					required
				/>
				<Button type="submit" class="min-h-11 self-start px-5">Lanjut periksa</Button>
			</form>
		</section>
	{/if}
</div>
