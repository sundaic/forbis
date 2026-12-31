<script lang="ts">
	import type { PageProps } from './$types';
	import { DoorClosed, KeyRound, Landmark, Store, UserRoundPen } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import BankFields from '#lib/components/toko/BankFields.svelte';
	import Confirm from '#lib/components/toko/Confirm.svelte';
	import ProfileFields from '#lib/components/toko/ProfileFields.svelte';
	import SectionTitle from '#lib/components/toko/SectionTitle.svelte';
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

<PageHeader title="Pengaturan toko" mascot="santriwati-point" noindex />

<div class="flex flex-col gap-4">
	<section
		class={[
			'rounded-2xl border p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6',
			business.is_open
				? 'border-primary/40 bg-linear-to-br from-primary/10 to-card'
				: 'border-gold/60 bg-linear-to-br from-warning/60 to-card'
		]}
	>
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div class="flex items-center gap-3">
				<span
					class={[
						'flex size-11 shrink-0 items-center justify-center rounded-full',
						business.is_open
							? 'bg-primary text-primary-foreground'
							: 'bg-warning text-warning-foreground'
					]}
					aria-hidden="true"
				>
					<Store class="size-5" />
				</span>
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
			class="flex flex-col gap-4 rounded-2xl border bg-card p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6"
		>
			<SectionTitle icon={UserRoundPen} title="Profil toko" />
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

	<section class="rounded-2xl border bg-card p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6">
		<SectionTitle icon={Landmark} title="Rekening pencairan" />
		<p class="my-3 rounded-xl bg-muted p-3 text-sm font-semibold">
			{business.bank.bank_name} · {last4(business.bank.bank_account)} · {business.bank.bank_holder}
		</p>
		{#if writable}
			<details open={form?.section === 'bank'}>
				<summary class="cursor-pointer py-3 text-sm font-semibold text-primary">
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
				<summary class="cursor-pointer py-3 text-sm font-semibold">Riwayat penggantian</summary>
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
		<section
			class="rounded-2xl border bg-card p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6"
		>
			<div class="mb-1"><SectionTitle icon={DoorClosed} title="Tutup usaha" /></div>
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
