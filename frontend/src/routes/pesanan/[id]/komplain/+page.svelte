<script lang="ts">
	import { MessageSquareWarning } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import DisputeThread from '#lib/components/buyer/DisputeThread.svelte';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import { busy, type FormState } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const success = $derived(form && 'success' in form ? form.success : undefined);
	const failure = $derived(form && 'message' in form ? (form as FormState) : undefined);
	const canOpen = $derived(['dibayar', 'dikirim'].includes(data.order.status));
	const RESOLUTION: Record<string, string> = {
		refund: 'Diputuskan: dana dikembalikan ke pembeli.',
		lanjut: 'Diputuskan: pesanan dilanjutkan.'
	};
</script>

<BackLink href="/pesanan/{data.order.id}" label="Kembali ke pesanan" />
<PageHeader title="Komplain pesanan #{data.order.id}" noindex>
	{#snippet actions()}
		{#if data.dispute}<StatusBadge kind="dispute" value={data.dispute.status} />{/if}
	{/snippet}
</PageHeader>

<div class="mx-auto max-w-2xl space-y-4">
	<FormMessage message={success} success />
	<FormMessage message={failure?.message} />

	{#if data.dispute}
		<section class="rounded-2xl border border-l-4 border-l-gold bg-card p-4 shadow-sm sm:p-6">
			<h2 class="flex items-center gap-2 font-bold">
				<MessageSquareWarning class="size-5 text-warning-foreground" aria-hidden="true" />
				Masalah yang dilaporkan
			</h2>
			<p class="mt-2 whitespace-pre-line">{data.dispute.reason}</p>
			<p class="mt-2 text-xs text-muted-foreground">{formatWib(data.dispute.created_at)}</p>
			{#if data.dispute.resolution}
				<p class="mt-3 rounded-xl bg-primary/10 p-3 text-sm font-semibold text-primary">
					{RESOLUTION[data.dispute.resolution] ?? 'Komplain sudah diputuskan.'}
				</p>
			{/if}
		</section>

		<DisputeThread messages={data.messages} canReply={data.dispute.status === 'terbuka'} />
		{#if data.meta}<Pagination meta={data.meta} />{/if}

		{#if data.dispute.status === 'terbuka'}
			<form
				method="POST"
				action="?/reply"
				enctype="multipart/form-data"
				{@attach enhance(busy)}
				class="space-y-3 rounded-2xl border bg-card p-4 sm:p-6"
			>
				<!-- Remounted after each send, which empties the fields. -->
				{#key data.meta?.total}
					<Field
						name="body"
						label="Pesanmu"
						multiline
						rows={3}
						value={failure?.values?.body}
						error={failure?.errors?.body}
						required
						maxlength={4000}
					/>
					<Field
						name="attachment"
						label="Lampiran foto atau PDF"
						type="file"
						accept="image/*,application/pdf"
						error={failure?.errors?.file_id ?? failure?.errors?.file}
					/>
				{/key}
				<Button type="submit" class="h-11 w-full sm:w-auto sm:px-6">Kirim pesan</Button>
			</form>
		{/if}
	{:else if canOpen}
		<form
			method="POST"
			action="?/open"
			enctype="multipart/form-data"
			{@attach enhance(busy)}
			class="space-y-4 rounded-2xl border bg-card p-4 sm:p-6"
		>
			<p class="text-sm text-muted-foreground">
				Coba hubungi penjual dulu lewat WhatsApp. Kalau belum beres, ajukan komplain: dana tetap
				ditahan dan admin ikut menengahi.
			</p>
			<Field
				name="reason"
				label="Apa masalahnya?"
				multiline
				value={failure?.values?.reason}
				error={failure?.errors?.reason}
				required
				minlength={3}
				maxlength={500}
			/>
			<Field
				name="attachment"
				label="Foto bukti"
				type="file"
				accept="image/*,application/pdf"
				error={failure?.errors?.file}
			/>
			<details>
				<summary
					class="flex h-11 cursor-pointer list-none items-center justify-center rounded-lg bg-destructive/10 text-sm font-medium text-destructive [&::-webkit-details-marker]:hidden"
				>
					Ajukan komplain
				</summary>
				<div class="mt-2 space-y-3 rounded-xl border bg-muted/50 p-3">
					<p class="text-sm">Komplain tidak bisa ditarik sendiri; keputusan ada di admin.</p>
					<Button type="submit" class="h-11 w-full">Ya, kirim komplain</Button>
				</div>
			</details>
		</form>
	{:else}
		<Empty
			title="Komplain tidak tersedia"
			description="Komplain bisa diajukan setelah pesanan dibayar dan sebelum selesai. Untuk hal lain, buat tiket bantuan."
			mascot="ustadz-point"
		>
			<Button variant="outline" class="h-11 px-4" href="/tiket/baru">Buat tiket bantuan</Button>
		</Empty>
	{/if}
</div>
