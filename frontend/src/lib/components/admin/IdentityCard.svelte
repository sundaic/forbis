<!-- Identity data is fetched only on request, because the API records every view. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { Eye, FileImage, ShieldCheck } from '@lucide/svelte';
	import type { AdminIdentityOut } from '#lib/api/index.js';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import Facts from './Facts.svelte';
	import type { AdminForm } from './types.js';

	let {
		businessId,
		identity,
		form
	}: { businessId: number; identity: AdminIdentityOut | null; form: AdminForm | null } = $props();

	const files = $derived([
		['ktp', 'Unduh foto KTP', identity?.has_ktp],
		['selfie', 'Unduh swafoto', identity?.has_selfie]
	] as const);
</script>

<section class="rounded-2xl border bg-card p-4 sm:p-6">
	<h2 class="mb-3 flex items-center gap-2 text-lg font-bold">
		<ShieldCheck class="size-5 text-primary" aria-hidden="true" /> Data identitas
	</h2>
	{#if identity}
		<Facts
			items={[
				['Nama sesuai KTP', identity.legal_name],
				['NIK', identity.nik],
				['Tempat lahir', identity.birth_place],
				['Tanggal lahir', identity.birth_date],
				['Alamat', identity.address],
				['Referensi alumni', identity.reference_name],
				['Telepon referensi', identity.reference_phone]
			]}
		/>
		<div class="mt-4 flex flex-wrap gap-2">
			{#each files as [kind, label, present] (kind)}
				{#if present}
					<Button
						variant="outline"
						class="min-h-11 px-4"
						href={resolve('/admin/usaha/[id]/identitas/[kind]', { id: String(businessId), kind })}
						data-sveltekit-reload
					>
						<FileImage aria-hidden="true" />
						{label}
					</Button>
				{/if}
			{/each}
		</div>
	{:else}
		<p class="mb-3 text-sm text-muted-foreground">
			NIK, alamat, KTP, dan swafoto bersifat rahasia. Setiap kali dibuka, namamu tercatat di log
			audit.
		</p>
		<FormMessage message={form?.id === 'identity' ? form.message : undefined} />
		<form method="post" action="?/identity" {@attach enhance(busy)} class="mt-2">
			<input type="hidden" name="form_id" value="identity" />
			<Button type="submit" variant="outline" class="min-h-11 px-4">
				<Eye aria-hidden="true" /> Lihat data identitas
			</Button>
		</form>
	{/if}
</section>
