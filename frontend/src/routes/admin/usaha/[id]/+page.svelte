<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { ArrowLeft, Store } from '@lucide/svelte';
	import type { AdminIdentityOut } from '#lib/api/index.js';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import BusinessActions from '#lib/components/admin/BusinessActions.svelte';
	import Facts from '#lib/components/admin/Facts.svelte';
	import IdentityCard from '#lib/components/admin/IdentityCard.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const business = $derived(data.business);
	const identity = $derived(
		form?.id === 'identity' && 'data' in form
			? ((form.data as { data: AdminIdentityOut } | undefined)?.data ?? null)
			: null
	);
	const category = $derived(data.categories.find((c) => c.id === business.category_id)?.name);
	const when = (iso: string | null) => (iso ? formatWib(iso) : null);
	const notes = $derived(Object.entries(business.review_notes ?? {}));
	import Section from '#lib/components/admin/Section.svelte';
</script>

<PageHeader title={business.name ?? `Usaha #${business.id}`} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/usaha')}>
			<ArrowLeft aria-hidden="true" /> Daftar usaha
		</Button>
	{/snippet}
</PageHeader>

<div class="mb-4 flex flex-wrap items-center gap-2">
	<StatusBadge kind="business" value={business.status} />
	{#if business.termination_requested_at}
		<span class="text-sm font-medium text-destructive">Sedang dalam proses pengakhiran</span>
	{/if}
</div>
<div class="mb-4">
	<!-- A conflict means the record moved on, so the form that failed may be gone. -->
	<FormMessage
		message={form?.success ?? (form?.code === 'CONFLICT' ? form.message : undefined)}
		success={Boolean(form?.success)}
	/>
</div>

<div class="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_22rem] xl:items-start">
	<div class="flex min-w-0 flex-col gap-4">
		<Section title="Profil usaha" icon={Store}>
			{#if business.logo_url}
				<img
					src={business.logo_url}
					alt="Logo usaha"
					class="mb-3 size-20 rounded-xl border object-cover"
				/>
			{/if}
			<Facts
				items={[
					['Pemilik', business.owner.name],
					['Email pemilik', business.owner.email],
					['Kategori', category],
					['Kota', business.city],
					['WhatsApp', business.whatsapp],
					['Pesantren', business.pesantren],
					['Angkatan', business.batch_year],
					[
						'Rekening',
						[business.bank.bank_name, business.bank.bank_account, business.bank.bank_holder]
							.filter(Boolean)
							.join(' · ')
					],
					['NIB', business.nib],
					['Sertifikat halal', business.halal_cert_no],
					['Deskripsi', business.description]
				]}
			/>
		</Section>

		<IdentityCard businessId={business.id} {identity} {form} />

		<details class="rounded-2xl border bg-card px-3 py-1 shadow-sm sm:px-5 sm:py-2">
			<summary class="cursor-pointer py-2.5 font-bold">
				Riwayat, verifikasi, dan tanda tangan
			</summary>
			<div class="mt-3 flex flex-col gap-4">
				<Facts
					items={[
						['Dibuat', when(business.created_at)],
						['Diajukan', when(business.submitted_at)],
						['Disetujui', when(business.approved_at)],
						['Alumni terverifikasi', when(business.alumni_verified_at)],
						['NIB terverifikasi', when(business.nib_verified_at)],
						['Tenggat NIB', when(business.nib_deadline_at)],
						['Halal terverifikasi', when(business.halal_verified_at)],
						...business.signatures.map(
							(s) =>
								[
									`Tanda tangan ${s.party === 'forbis' ? 'Forbis' : 'mitra'} (versi #${s.version_id})`,
									`${s.signed_name}, ${formatWib(s.signed_at)}`
								] as const
						)
					]}
				/>
				{#if notes.length}
					<div>
						<h3 class="font-semibold">Catatan review terakhir</h3>
						<ul class="list-disc pl-5 text-sm">
							{#each notes as [step, note] (step)}<li>{note}</li>{/each}
						</ul>
					</div>
				{/if}
			</div>
		</details>
	</div>

	<aside
		aria-label="Tindakan"
		class="min-w-0 xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
	>
		<h2 class="mb-3 text-lg font-bold">Tindakan</h2>
		<BusinessActions
			{business}
			categories={data.categories}
			role={data.user?.role ?? ''}
			adminName={data.user?.name ?? ''}
			{form}
		/>
	</aside>
</div>
