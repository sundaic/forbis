<!-- Data export and account deletion, folded away. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import { ChevronDown, Download, Trash2 } from '@lucide/svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { StepState } from '#lib/server/account.js';

	let { form }: { form: StepState | null } = $props();

	const mine = $derived(form?.which === 'delete' ? form : null);
</script>

<section
	aria-labelledby="data-saya"
	class="rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6"
>
	<h2 id="data-saya" class="mb-1 text-lg font-bold">Data saya</h2>
	<p class="mb-4 text-sm text-muted-foreground">
		Unduh salinan profil, persetujuan, pesanan, toko, dan tiketmu (berkas JSON).
	</p>
	<Button href="/akun/data" variant="outline" class="min-h-11" download data-sveltekit-reload>
		<Download aria-hidden="true" /> Unduh data saya
	</Button>
</section>

<details class="group rounded-2xl border border-destructive/30 bg-card" open={Boolean(mine)}>
	<summary
		class="flex min-h-14 cursor-pointer list-none items-center gap-3 px-4 font-bold text-destructive sm:px-6"
	>
		<Trash2 class="size-5" aria-hidden="true" />
		Hapus akun
		<ChevronDown class="ml-auto size-5 group-open:rotate-180" aria-hidden="true" />
	</summary>
	<form
		method="POST"
		action="?/delete"
		{@attach enhance(busy)}
		class="flex flex-col gap-3 px-4 pb-4 sm:px-6 sm:pb-6"
	>
		<p class="text-sm">
			Data pribadimu dihapus dan tidak bisa dikembalikan; catatan keuangan tetap disimpan. Akun
			tidak bisa dihapus selama masih ada pesanan, refund, atau toko yang belum selesai.
		</p>
		<FormMessage message={mine?.message} />
		<label class="flex min-h-11 items-center gap-3 text-sm font-medium">
			<input type="checkbox" name="yakin" required class="size-5 shrink-0 accent-destructive" />
			Saya mengerti, hapus akun saya
		</label>
		<div>
			<Button type="submit" variant="destructive" class="min-h-11">Hapus akun permanen</Button>
		</div>
	</form>
</details>
