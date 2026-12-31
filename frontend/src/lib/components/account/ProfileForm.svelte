<script lang="ts">
	import { enhance } from '$app/forms';
	import type { MeOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { StepState } from '#lib/server/account.js';

	let { me, form }: { me: MeOut; form: StepState | null } = $props();

	const mine = $derived(form?.which === 'profile' ? form : null);
	const value = (name: 'name' | 'phone' | 'address' | 'city' | 'postal_code') =>
		mine?.values?.[name] ?? me[name] ?? '';
</script>

<section
	aria-labelledby="profil"
	class="rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6"
>
	<h2 id="profil" class="mb-1 text-lg font-bold">Data diri</h2>
	<p class="mb-4 text-sm text-muted-foreground">Dipakai mengisi alamat saat kamu memesan.</p>
	<form
		method="POST"
		action="?/profile"
		{@attach enhance(busy)}
		class="grid grid-cols-1 gap-4 sm:grid-cols-2"
	>
		<div class="sm:col-span-2">
			<FormMessage message={mine?.success ?? mine?.message} success={Boolean(mine?.success)} />
		</div>
		<Field
			name="name"
			label="Nama lengkap"
			required
			maxlength={100}
			autocomplete="name"
			value={value('name')}
			error={mine?.errors?.name}
		/>
		<Field
			name="phone"
			label="Nomor HP"
			type="tel"
			maxlength={20}
			autocomplete="tel"
			value={value('phone')}
			error={mine?.errors?.phone}
		/>
		<div class="sm:col-span-2">
			<Field
				name="address"
				label="Alamat"
				multiline
				rows={3}
				maxlength={500}
				autocomplete="street-address"
				value={value('address')}
				error={mine?.errors?.address}
			/>
		</div>
		<Field
			name="city"
			label="Kota/kabupaten"
			maxlength={100}
			autocomplete="address-level2"
			value={value('city')}
			error={mine?.errors?.city}
		/>
		<Field
			name="postal_code"
			label="Kode pos"
			inputmode="numeric"
			pattern={'[0-9]{5}'}
			maxlength={5}
			autocomplete="postal-code"
			value={value('postal_code')}
			error={mine?.errors?.postal_code}
		/>
		<div class="sm:col-span-2">
			<Button type="submit" size="lg" class="min-h-11 w-full sm:w-auto">Simpan perubahan</Button>
		</div>
	</form>
</section>
