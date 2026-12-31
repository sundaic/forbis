<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { Users } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import FilterBar from '#lib/components/admin/FilterBar.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { ROLE_LABELS, toOptions } from '#lib/components/admin/labels.js';
	import { Badge } from '#lib/components/ui/badge/index.js';

	let { data, form }: PageProps = $props();

	const adminRoles = toOptions(ROLE_LABELS).filter((option) => option.value !== 'user');
</script>

<PageHeader title="Pengguna" description="Akun pembeli, mitra, dan admin." noindex />

<div class="mb-4">
	<ActionForm
		id="create"
		action="?/create"
		title="Buat akun admin"
		submit="Buat akun"
		description="TOTP didaftarkan terpisah lewat CLI sebelum admin bisa masuk."
		{form}
	>
		{#snippet children(state: AdminForm)}
			<Field
				name="name"
				label="Nama"
				required
				minlength={2}
				maxlength={100}
				value={state.values?.name ?? ''}
				error={state.errors?.name}
			/>
			<Field
				name="email"
				label="Email"
				type="email"
				required
				maxlength={254}
				value={state.values?.email ?? ''}
				error={state.errors?.email}
			/>
			<Field
				name="phone"
				label="Nomor HP"
				type="tel"
				required
				value={state.values?.phone ?? ''}
				error={state.errors?.phone}
			/>
			<Field
				name="role"
				label="Peran"
				required
				options={adminRoles}
				value={state.values?.role ?? 'verifikator'}
				error={state.errors?.role}
			/>
		{/snippet}
	</ActionForm>
</div>

<FilterBar
	search="Cari nama atau email"
	selects={[
		{ name: 'role', label: 'Peran', options: toOptions(ROLE_LABELS) },
		{
			name: 'disabled',
			label: 'Akses',
			options: [
				{ value: 'false', label: 'Aktif' },
				{ value: 'true', label: 'Dinonaktifkan' }
			]
		}
	]}
/>

{#if data.users.length}
	<RowList
		rows={data.users.map((user) => ({
			key: user.id,
			href: resolve('/admin/pengguna/[id]', { id: String(user.id) }),
			title: user.name,
			details: [user.email, ROLE_LABELS[user.role as keyof typeof ROLE_LABELS] ?? user.role],
			disabled: Boolean(user.disabled_at)
		}))}
	>
		{#snippet badge(row: { disabled: boolean })}
			{#if row.disabled}<Badge variant="destructive">Dinonaktifkan</Badge>{/if}
		{/snippet}
	</RowList>
{:else}
	<Empty
		title="Tidak ada pengguna"
		description="Coba ubah filter atau kata kuncinya."
		icon={Users}
	/>
{/if}
<Pagination meta={data.meta} />
