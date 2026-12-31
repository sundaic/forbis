<script lang="ts">
	import type { PageProps } from './$types';
	import { KeyRound, Store } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import BankFields from '#lib/components/toko/BankFields.svelte';
	import Confirm from '#lib/components/toko/Confirm.svelte';
	import ProfileFields from '#lib/components/toko/ProfileFields.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const business = $derived(data.business);
	// A suspended business can read its settings but not change them.
	const writable = $derived(data.status === 'aktif');

	/** The outcome of one section's form. */
	function of(section: string) {
		const mine = form?.section === section ? form : null;
		return {
			message: mine && 'message' in mine ? mine.message : null,
			success: mine && 'success' in mine ? mine.success : null,
			errors: (mine && 'errors' in mine ? mine.errors : {}) as Record<string, string>,
			values: (mine && 'values' in mine ? mine.values : {}) as Record<string, string>
		};
	}
	const open = $derived(of('open'));
	const profile = $derived(of('profile'));
	const bank = $derived(of('bank'));
	const close = $derived(of('close'));
	const last4 = (account: string | null) => (account ? `•••• ${account.slice(-4)}` : '-');
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader title="Pengaturan toko" noindex />

<div class="flex flex-col gap-4">
	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div class="flex items-center gap-3">
				<Store class="size-6 text-primary" aria-hidden="true" />
				<div>
					<h2 class="font-bold">{business.is_open ? 'Toko buka' : 'Toko tutup sementara'}</h2>
					<p class="text-sm text-muted-foreground">
						{#if !writable}
							Selama ditangguhkan, pembeli tidak bisa memesan.
						{:else}
							{business.is_open
								? 'Pembeli bisa memesan.'
								: 'Produk tetap terlihat, tapi tidak bisa dipesan.'}
						{/if}
					</p>
				</div>
			</div>
			{#if writable}
				<form method="POST" action="?/open" {@attach enhance(busy)}>
					<input type="hidden" name="is_open" value={String(!business.is_open)} />
					<Button type="submit" variant={business.is_open ? 'outline' : 'default'}>
						{business.is_open ? 'Tutup sementara' : 'Buka toko'}
					</Button>
				</form>
			{/if}
		</div>
		<FormMessage message={open.message} />
		<FormMessage success message={open.success} />
	</section>

	{#if writable}
		<form
			method="POST"
			action="?/profile"
			enctype="multipart/form-data"
			{@attach enhance(busy)}
			class="flex flex-col gap-4 rounded-2xl border bg-card p-4 sm:p-6"
		>
			<h2 class="text-lg font-bold">Profil toko</h2>
			<ProfileFields
				values={{ ...business, ...profile.values }}
				errors={profile.errors}
				categories={data.categories}
			/>
			<Field
				name="open_hours"
				label="Jam buka"
				placeholder="Senin–Sabtu, 08.00–17.00 WIB"
				value={profile.values.open_hours ?? business.open_hours ?? ''}
				error={profile.errors.open_hours}
				maxlength={200}
			/>
			<Field
				name="service_area"
				label="Jangkauan layanan"
				placeholder="Bandung Raya"
				value={profile.values.service_area ?? business.service_area ?? ''}
				error={profile.errors.service_area}
				maxlength={200}
			/>
			<FormMessage message={profile.message} />
			<FormMessage success message={profile.success} />
			<Button type="submit" size="lg">Simpan profil</Button>
		</form>
	{/if}

	<section class="rounded-2xl border bg-card p-4 sm:p-6">
		<h2 class="text-lg font-bold">Rekening pencairan</h2>
		<p class="mb-3 text-sm">
			{business.bank.bank_name} · {last4(business.bank.bank_account)} · {business.bank.bank_holder}
		</p>
		{#if writable}
			<details open={form?.section === 'bank'}>
				<summary class="min-h-11 cursor-pointer text-sm font-semibold text-primary">
					Ganti rekening
				</summary>
				<form method="POST" action="?/bank" {@attach enhance(busy)} class="flex flex-col gap-4">
					<p class="text-sm text-muted-foreground">
						Setelah diganti, pencairan ditahan 72 jam demi keamanan.
					</p>
					<BankFields values={bank.values} errors={bank.errors} />
					<div class="flex flex-wrap items-end gap-3">
						<div class="min-w-40 flex-1">
							<Field
								name="code"
								label="Kode OTP dari email"
								inputmode="numeric"
								autocomplete="one-time-code"
								error={bank.errors.otp_code}
								required
								maxlength={10}
							/>
						</div>
						<Button type="submit" variant="outline" formaction="?/otp" formnovalidate>
							<KeyRound class="size-4" aria-hidden="true" />Kirim kode
						</Button>
					</div>
					<FormMessage message={bank.message} />
					<FormMessage success message={bank.success} />
					<Button type="submit" size="lg">Simpan rekening baru</Button>
				</form>
			</details>
		{/if}
		{#if data.history.length}
			<details class="mt-3">
				<summary class="min-h-11 cursor-pointer text-sm font-semibold">Riwayat penggantian</summary>
				<ul class="divide-y text-sm">
					{#each data.history as change (change.id)}
						<li class="py-2">
							<p>
								{change.old_bank_name}
								{last4(change.old_bank_account)} → {change.new_bank_name}
								{last4(change.new_bank_account)}
							</p>
							<p class="text-xs text-muted-foreground">{formatWib(change.created_at)}</p>
						</li>
					{/each}
				</ul>
			</details>
		{/if}
	</section>

	{#if writable}
		<section class="rounded-2xl border bg-card p-4 sm:p-6">
			<h2 class="mb-1 text-lg font-bold">Tutup usaha</h2>
			<p class="mb-3 text-sm text-muted-foreground">
				Hanya bisa bila tidak ada pesanan, saldo, atau komplain yang belum selesai.
			</p>
			<FormMessage message={close.message} />
			<Confirm
				label="Tutup usaha permanen"
				warning="Toko dan produkmu tidak akan tampil lagi. Tindakan ini tidak bisa dibatalkan."
			>
				<form method="POST" action="?/close" {@attach enhance(busy)}>
					<Button type="submit" variant="destructive">Ya, tutup usaha saya</Button>
				</form>
			</Confirm>
		</section>
	{/if}
</div>
