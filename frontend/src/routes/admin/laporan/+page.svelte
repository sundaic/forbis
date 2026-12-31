<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import type { AdminReportOut } from '#lib/api/index.js';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import { REPORT_TARGET_LABELS } from '#lib/components/admin/labels.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	// User pages are superadmin only, so others get plain text.
	function target(report: AdminReportOut): string | undefined {
		const id = String(report.target_id);
		if (report.target_type === 'product') return resolve('/admin/produk/[id]', { id });
		if (report.target_type === 'business') return resolve('/admin/usaha/[id]', { id });
		if (data.user?.role === 'superadmin') return resolve('/admin/pengguna/[id]', { id });
		return undefined;
	}
</script>

<PageHeader title="Laporan" description="Aduan pengguna soal produk, usaha, atau akun." noindex />
<Filters
	fields={[
		{
			name: 'status',
			label: 'Status',
			options: { baru: 'Baru', ditindak: 'Ditindak', ditolak: 'Ditolak' }
		},
		{ name: 'target_type', label: 'Sasaran', options: REPORT_TARGET_LABELS }
	]}
/>
<!-- A filtered list drops the decided report together with its form. -->
<div class="mb-3">
	<FormMessage message={form?.success ?? form?.message} success={Boolean(form?.success)} />
</div>

{#if data.reports.length}
	<ul class="flex flex-col gap-2">
		{#each data.reports as report (report.id)}
			{const href = $derived(target(report))}
			<li
				class={[
					'rounded-2xl border border-l-4 bg-card p-3 shadow-sm sm:px-4',
					report.status === 'baru' ? 'border-l-gold' : 'border-l-border'
				]}
			>
				<p class="flex flex-wrap items-center gap-2 font-semibold break-words">
					{REPORT_TARGET_LABELS[report.target_type]}:
					{#if href}
						<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved above -->
						<a class="text-primary underline" {href}>
							{report.target_label ?? `#${report.target_id}`}
						</a>
					{:else}
						{report.target_label ?? `#${report.target_id}`}
					{/if}
					<StatusBadge kind="report" value={report.status} />
				</p>
				<p class="mt-2 break-words whitespace-pre-line">{report.reason}</p>
				<p class="mt-1 text-sm text-muted-foreground">
					Pelapor #{report.reporter_id} · {formatWib(report.created_at)}
				</p>
				{#if report.note}
					<p class="mt-2 rounded-lg bg-muted p-3 text-sm break-words">Catatan: {report.note}</p>
				{/if}
				{#if report.status === 'baru'}
					<div class="mt-3">
						<ActionForm
							id="decide-{report.id}"
							action="?/decide"
							title="Putuskan"
							submit="Simpan keputusan"
							description="Keputusan tidak bisa diubah lagi."
							{form}
						>
							{#snippet children(state: AdminForm)}
								<input type="hidden" name="report_id" value={report.id} />
								<Field
									id="decide-{report.id}-status"
									name="status"
									label="Keputusan"
									required
									value={state.values?.status ?? 'ditindak'}
									options={[
										{ value: 'ditindak', label: 'Sudah ditindak' },
										{ value: 'ditolak', label: 'Ditolak, tidak melanggar' }
									]}
									error={state.errors?.status}
								/>
								<Field
									id="decide-{report.id}-note"
									name="note"
									label="Catatan"
									multiline
									rows={2}
									maxlength={500}
									value={state.values?.note ?? ''}
									error={state.errors?.note}
								/>
							{/snippet}
						</ActionForm>
					</div>
				{/if}
			</li>
		{/each}
	</ul>
{:else}
	<Empty
		title="Tidak ada laporan"
		description="Belum ada yang perlu ditangani."
		mascot="santriwati-cheer"
	/>
{/if}
<Pagination meta={data.meta} />
