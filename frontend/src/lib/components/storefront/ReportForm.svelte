<script lang="ts">
	import { Flag } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';

	let {
		signedIn,
		loginHref,
		state,
		reported
	}: {
		signedIn: boolean;
		loginHref: string;
		state: FormState | null;
		reported: boolean;
	} = $props();
</script>

<details class="rounded-2xl border bg-card" open={Boolean(state) || reported}>
	<summary
		class="flex min-h-12 cursor-pointer items-center gap-2 px-4 text-sm font-semibold text-muted-foreground"
	>
		<Flag class="size-4" aria-hidden="true" />
		Laporkan produk ini
	</summary>
	<div class="border-t p-4">
		{#if reported}
			<FormMessage success message="Laporan terkirim. Terima kasih, tim kami akan meninjaunya." />
		{:else if signedIn}
			<form method="POST" action="?/lapor" {@attach enhance(busy)} class="flex flex-col gap-3">
				<FormMessage message={state?.message} />
				<Field
					name="reason"
					label="Alasan"
					hint="Contoh: barang terlarang, tidak halal, atau menipu."
					multiline
					rows={3}
					required
					minlength={3}
					maxlength={500}
					value={state?.values?.reason}
					error={state?.errors?.reason}
				/>
				<Button type="submit" variant="destructive" class="min-h-11 self-start rounded-full px-5">
					Kirim laporan
				</Button>
			</form>
		{:else}
			<p class="text-sm">Masuk dulu supaya laporanmu bisa kami tindak lanjuti.</p>
			<Button href={loginHref} variant="outline" class="mt-3 min-h-11 rounded-full px-5">
				Masuk untuk melapor
			</Button>
		{/if}
	</div>
</details>
