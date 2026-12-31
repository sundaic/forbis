<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';

	let { data, form }: PageProps = $props();

	const settings = $derived(data.settings);
	const failure = $derived(form && !form.success ? form : null);
	const errors = $derived<Record<string, string>>(
		failure && 'errors' in failure ? (failure.errors ?? {}) : {}
	);
	const typed = $derived<Record<string, string>>(
		failure && 'values' in failure ? (failure.values ?? {}) : {}
	);

	const toggle = (name: 'payments_enabled' | 'maintenance_mode') =>
		failure ? name in typed : settings[name];

	const NUMBERS = [
		['min_order_amount', 'Minimum pesanan (Rp)', 1, 100_000_000],
		['max_order_amount', 'Maksimum pesanan (Rp)', 1, 100_000_000],
		['max_open_orders_per_buyer', 'Pesanan terbuka per pembeli', 1, 100],
		['qris_fee_estimate_bps', 'Perkiraan biaya QRIS (bps, 100 = 1%)', 0, 1000],
		['payout_bank_fee_estimate', 'Perkiraan biaya transfer pencairan (Rp)', 0, 100_000]
	] as const;
	const DEADLINES = [
		['diajukan', 'Menunggu penjual'],
		['ditawarkan', 'Menunggu pembeli menerima penawaran'],
		['menunggu_bayar', 'Menunggu pembayaran']
	] as const;

	const card =
		'grid min-w-0 grid-cols-1 gap-3 rounded-2xl border bg-card p-3 shadow-sm sm:grid-cols-2 sm:p-5';
</script>

<PageHeader title="Pengaturan" description="Berlaku untuk seluruh aplikasi." noindex />

<form method="post" action="?/save" {@attach enhance(busy)} class="flex max-w-3xl flex-col gap-4">
	<input type="hidden" name="form_id" value="save" />
	<FormMessage
		message={form?.success ?? (failure && 'message' in failure ? failure.message : undefined)}
		success={Boolean(form?.success)}
	/>

	<fieldset class={card}>
		<legend class="sr-only">Saklar</legend>
		<p class="font-bold sm:col-span-2" aria-hidden="true">Saklar</p>
		<label class="flex min-h-11 items-center gap-3 font-medium">
			<input
				type="checkbox"
				name="payments_enabled"
				checked={toggle('payments_enabled')}
				class="size-5 accent-primary"
			/>
			Pembayaran aktif
		</label>
		<label class="flex min-h-11 items-center gap-3 font-medium">
			<input
				type="checkbox"
				name="maintenance_mode"
				checked={toggle('maintenance_mode')}
				class="size-5 accent-primary"
			/>
			Mode pemeliharaan (situs ditutup sementara)
		</label>
	</fieldset>

	<fieldset class={card}>
		<legend class="sr-only">Batas dan biaya</legend>
		<p class="font-bold sm:col-span-2" aria-hidden="true">Batas dan biaya</p>
		{#each NUMBERS as [name, label, min, max] (name)}
			<Field
				{name}
				{label}
				type="number"
				{min}
				{max}
				required
				value={typed[name] ?? String(settings[name])}
				error={errors[name]}
			/>
		{/each}
	</fieldset>

	<fieldset class={card}>
		<legend class="sr-only">Tenggat pesanan (jam)</legend>
		<p class="font-bold sm:col-span-2" aria-hidden="true">Tenggat pesanan (jam)</p>
		{#each DEADLINES as [name, label] (name)}
			<Field
				{name}
				{label}
				type="number"
				min="1"
				max="720"
				required
				value={typed[name] ?? String(settings.order_deadline_hours[name])}
				error={errors[`order_deadline_hours.${name}`]}
			/>
		{/each}
		{#if errors.order_deadline_hours}
			<p class="text-sm text-destructive">{errors.order_deadline_hours}</p>
		{/if}
	</fieldset>

	<details
		class="rounded-2xl border bg-card px-3 py-1 shadow-sm sm:px-5 sm:py-2"
		open={Boolean(failure)}
	>
		<summary class="cursor-pointer py-2.5 font-bold"> Hari libur dan versi aplikasi </summary>
		<div class="mt-3 flex flex-col gap-4">
			<Field
				name="holidays"
				label="Hari libur"
				multiline
				rows={6}
				hint="Satu tanggal per baris, format 2027-01-01."
				value={typed.holidays ?? settings.holidays.join('\n')}
				error={errors.holidays}
			/>
			<Field
				name="min_app_version"
				label="Versi Android minimum"
				hint="Contoh 1.2.0. Kosongkan bila tidak dibatasi."
				value={typed.min_app_version ?? settings.min_app_version}
				error={errors.min_app_version}
			/>
		</div>
	</details>

	<div class="rounded-2xl sm:sticky sm:bottom-2 sm:border sm:bg-card/95 sm:p-2 sm:shadow-lg">
		<Button type="submit" class="min-h-11 w-full px-6 sm:w-auto">Simpan pengaturan</Button>
	</div>
</form>
