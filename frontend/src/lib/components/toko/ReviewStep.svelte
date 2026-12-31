<script lang="ts">
	import type { ApplicationOut, CategoryOut } from '#lib/api/index.js';
	import type { FormState } from '#lib/forms.js';

	let {
		application,
		categories,
		versions,
		form
	}: {
		application: ApplicationOut;
		categories: CategoryOut[];
		versions: { terms: string; privacy: string };
		form: FormState | null;
	} = $props();

	// A calendar date: read and shown in UTC so no timezone can shift the day.
	const birthDate = (iso: string | null | undefined) =>
		iso && new Date(iso).toLocaleDateString('id-ID', { dateStyle: 'long', timeZone: 'UTC' });

	const groups = $derived.by(() => {
		const { identity, alumni, business, bank } = application;
		return [
			{
				step: 'identitas',
				title: 'Identitas',
				rows: [
					['Nama', identity.legal_name],
					['NIK', identity.nik_masked],
					[
						'Lahir',
						[identity.birth_place, birthDate(identity.birth_date)].filter(Boolean).join(', ')
					],
					['Alamat', identity.address]
				]
			},
			{
				step: 'alumni',
				title: 'Alumni',
				rows: [
					['Pesantren', alumni.pesantren],
					['Angkatan', alumni.batch_year],
					['Rujukan', [alumni.reference_name, alumni.reference_phone].filter(Boolean).join(' · ')]
				]
			},
			{
				step: 'usaha',
				title: 'Usaha',
				rows: [
					['Nama', business.name],
					['Kategori', categories.find((c) => c.id === business.category_id)?.name],
					['Kota', business.city],
					['WhatsApp', business.whatsapp],
					['NIB', business.nib]
				]
			},
			{
				step: 'rekening',
				title: 'Rekening',
				rows: [
					['Bank', bank.bank_name],
					['Nomor', bank.bank_account],
					['Pemilik', bank.bank_holder]
				]
			}
		];
	});
	// The API reports unfinished steps by field names the seller never sees; name the step instead.
	const titles: Record<string, string> = {
		identity: 'Identitas',
		alumni: 'Alumni',
		business: 'Usaha',
		bank: 'Rekening'
	};
	const missing = $derived(
		Object.entries(form?.errors ?? {}).map(
			([field, message]) =>
				[field, titles[field] ? `Langkah ${titles[field]} belum lengkap.` : message] as const
		)
	);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

{#each groups as group (group.step)}
	<section class="rounded-2xl border border-l-4 border-l-primary bg-muted/30 p-3">
		<div class="flex items-center justify-between gap-2">
			<h3 class="font-bold">{group.title}</h3>
			<a
				href={`?langkah=${group.step}`}
				class="inline-flex min-h-11 items-center text-sm font-semibold text-primary underline"
			>
				Ubah<span class="sr-only"> {group.title}</span>
			</a>
		</div>
		<dl class="grid grid-cols-[6rem_1fr] gap-x-3 gap-y-1 text-sm">
			{#each group.rows as [label, value] (label)}
				<dt class="text-muted-foreground">{label}</dt>
				<dd class="min-w-0 break-words">{value || 'Belum diisi'}</dd>
			{/each}
		</dl>
	</section>
{/each}
{#if missing.length}
	<ul class="list-disc pl-5 text-sm text-destructive">
		{#each missing as [field, message] (field)}
			<li>{message}</li>
		{/each}
	</ul>
{/if}
<label class="flex items-start gap-3 rounded-xl bg-muted p-3 text-sm">
	<input
		type="checkbox"
		name="declarations"
		required
		class="mt-0.5 size-5 shrink-0 accent-primary"
	/>
	<span>
		Saya menyatakan semua data benar, usaha ini milik saya, barang yang dijual halal dan tidak
		terlarang, serta saya menyetujui
		<a href="/syarat" target="_blank" class="font-semibold text-primary underline">
			Syarat Layanan
		</a>
		(versi {versions.terms}) dan
		<a href="/privasi" target="_blank" class="font-semibold text-primary underline">
			Kebijakan Privasi
		</a>
		(versi {versions.privacy}).
	</span>
</label>
<input type="hidden" name="terms_version" value={versions.terms} />
<input type="hidden" name="privacy_version" value={versions.privacy} />
