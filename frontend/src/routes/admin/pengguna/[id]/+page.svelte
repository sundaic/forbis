<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { ArrowLeft, Store, UserRound } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import Facts from '#lib/components/admin/Facts.svelte';
	import ReasonField from '#lib/components/admin/ReasonField.svelte';
	import { ROLE_LABELS, toOptions } from '#lib/components/admin/labels.js';
	import { Badge } from '#lib/components/ui/badge/index.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const account = $derived(data.account);
	const anonymized = $derived(account.email.startsWith('deleted+'));
	const self = $derived(account.email === data.ownEmail);
	const role = $derived(ROLE_LABELS[account.role as keyof typeof ROLE_LABELS] ?? account.role);
	import Section from '#lib/components/admin/Section.svelte';
</script>

<PageHeader title={account.name} description={account.email} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/pengguna')}>
			<ArrowLeft aria-hidden="true" /> Daftar pengguna
		</Button>
	{/snippet}
</PageHeader>

<div class="mb-4 flex flex-wrap items-center gap-2">
	<Badge variant="secondary">{role}</Badge>
	{#if account.disabled_at}<Badge variant="destructive">Dinonaktifkan</Badge>{/if}
</div>
<div class="mb-4">
	<FormMessage
		message={form?.success ??
			(data.created && !form
				? 'Akun admin dibuat. Daftarkan TOTP-nya lewat CLI sebelum dipakai masuk.'
				: undefined)}
		success
	/>
</div>

<div class="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_22rem] xl:items-start">
	<Section title="Akun" icon={UserRound}>
		<Facts
			items={[
				['Nomor HP', account.phone],
				['Alamat', [account.address, account.city, account.postal_code].filter(Boolean).join(', ')],
				['Email terverifikasi', account.email_verified_at && formatWib(account.email_verified_at)],
				['Terdaftar', formatWib(account.created_at)],
				['Dinonaktifkan', account.disabled_at && formatWib(account.disabled_at)],
				['Sesi aktif', account.active_sessions]
			]}
		/>
		{#if account.business}
			<p class="mt-4 flex flex-wrap items-center gap-2">
				<Store class="size-4 text-primary" aria-hidden="true" />
				<a
					class="font-semibold text-primary underline"
					href={resolve('/admin/usaha/[id]', { id: String(account.business.id) })}
				>
					Lihat usahanya
				</a>
				<StatusBadge kind="business" value={account.business.status} />
			</p>
		{/if}
	</Section>

	{#if !anonymized}
		<aside
			aria-label="Tindakan"
			class="flex min-w-0 flex-col gap-2 xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
		>
			<h2 class="text-lg font-bold">Tindakan</h2>
			<ActionForm id="edit" action="?/edit" title="Ubah nama atau nomor" submit="Simpan" {form}>
				{#snippet children(state: AdminForm)}
					<Field
						name="name"
						label="Nama"
						minlength={2}
						maxlength={100}
						value={state.values?.name ?? account.name}
						error={state.errors?.name}
					/>
					<Field
						name="phone"
						label="Nomor HP"
						type="tel"
						value={state.values?.phone ?? account.phone ?? ''}
						error={state.errors?.phone}
					/>
					<ReasonField prefix="edit" {state} />
				{/snippet}
			</ActionForm>
			<ActionForm
				id="email"
				action="?/email"
				title="Ganti email"
				description="Semua sesi dicabut dan pencairan mitra ditahan 72 jam."
				{form}
			>
				{#snippet children(state: AdminForm)}
					<Field
						name="new_email"
						label="Email baru"
						type="email"
						required
						maxlength={254}
						value={state.values?.new_email ?? ''}
						error={state.errors?.new_email}
					/>
					<ReasonField prefix="email" {state} />
				{/snippet}
			</ActionForm>
			<ActionForm
				id="sessions"
				action="?/sessions"
				title="Keluarkan dari semua perangkat"
				submit="Cabut semua sesi"
				{form}
			>
				{#snippet children(state: AdminForm)}<ReasonField prefix="sessions" {state} />{/snippet}
			</ActionForm>
			{#if !self}
				<ActionForm
					id="role"
					action="?/role"
					title="Ubah peran"
					description="Akun yang pernah belanja atau punya usaha tidak bisa jadi admin."
					{form}
				>
					{#snippet children(state: AdminForm)}
						<Field
							name="role"
							label="Peran baru"
							required
							options={toOptions(ROLE_LABELS)}
							value={state.values?.role ?? account.role}
							error={state.errors?.role}
						/>
						<ReasonField prefix="role" {state} />
					{/snippet}
				</ActionForm>
				{#if account.disabled_at}
					<ActionForm id="enable" action="?/enable" title="Aktifkan kembali" {form}>
						{#snippet children(state: AdminForm)}<ReasonField prefix="enable" {state} />{/snippet}
					</ActionForm>
				{:else}
					<ActionForm id="disable" action="?/disable" title="Nonaktifkan akun" danger {form}>
						{#snippet children(state: AdminForm)}<ReasonField prefix="disable" {state} />{/snippet}
					</ActionForm>
				{/if}
				<ActionForm
					id="anonymize"
					action="?/anonymize"
					title="Anonimkan akun"
					submit="Anonimkan permanen"
					description="Data pribadi dihapus permanen. Hanya bisa bila tidak ada kewajiban."
					danger
					{form}
				>
					{#snippet children(state: AdminForm)}<ReasonField prefix="anonymize" {state} />{/snippet}
				</ActionForm>
			{/if}
		</aside>
	{/if}
</div>
