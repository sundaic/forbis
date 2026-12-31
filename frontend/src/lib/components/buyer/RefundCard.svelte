<script lang="ts">
	import { FileCheck } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import type { PartyRefundOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { busy, type FormState } from '#lib/forms.js';

	let { refund, form }: { refund: PartyRefundOut; form?: FormState } = $props();

	const account = $derived(refund.destination);
</script>

<section class="space-y-4 rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6">
	<div class="rounded-2xl bg-primary/10 p-3 sm:p-4">
		<div class="flex flex-wrap items-center justify-between gap-2">
			<p class="text-2xl font-extrabold text-primary tabular-nums sm:text-3xl">
				{formatRupiah(refund.amount)}
			</p>
			<StatusBadge kind="refund" value={refund.status} />
		</div>
		<p class="text-xs text-muted-foreground">Diperbarui {formatWib(refund.updated_at)}</p>
	</div>

	{#if refund.status === 'menunggu_data'}
		<form method="POST" {@attach enhance(busy)} class="space-y-4">
			<input type="hidden" name="refund_id" value={refund.id} />
			<p class="text-sm">
				Ke rekening atau e-wallet mana dananya kami kirim? Periksa baik-baik, setelah diproses tidak
				bisa diubah.
			</p>
			<Field
				id="bank_name-{refund.id}"
				name="bank_name"
				label="Nama bank / e-wallet"
				value={form?.values?.bank_name}
				error={form?.errors?.bank_name}
				required
				minlength={2}
				maxlength={60}
			/>
			<Field
				id="account_number-{refund.id}"
				name="account_number"
				label="Nomor rekening"
				inputmode="numeric"
				value={form?.values?.account_number}
				error={form?.errors?.account_number}
				required
				minlength={5}
				maxlength={50}
			/>
			<Field
				id="account_holder-{refund.id}"
				name="account_holder"
				label="Atas nama"
				value={form?.values?.account_holder}
				error={form?.errors?.account_holder}
				required
				minlength={2}
				maxlength={100}
			/>
			<Button type="submit" class="h-11 w-full">Kirim rekening tujuan</Button>
		</form>
	{:else}
		{#if account}
			<dl class="grid grid-cols-1 gap-2 text-sm sm:grid-cols-3">
				<div>
					<dt class="text-muted-foreground">Bank</dt>
					<dd class="font-medium">{account.bank_name}</dd>
				</div>
				<div>
					<dt class="text-muted-foreground">Nomor</dt>
					<dd class="font-medium break-all">{account.account_number}</dd>
				</div>
				<div>
					<dt class="text-muted-foreground">Atas nama</dt>
					<dd class="font-medium">{account.account_holder}</dd>
				</div>
			</dl>
		{/if}
		<p class="text-sm text-muted-foreground">
			{refund.status === 'terkirim'
				? 'Dana sudah ditransfer.'
				: 'Admin mentransfer secara manual, paling lambat 7 hari kerja.'}
		</p>
		{#if refund.proof_file_id}
			<Button
				variant="outline"
				class="h-11 px-4"
				href="/berkas/{refund.proof_file_id}"
				data-sveltekit-reload
			>
				<FileCheck aria-hidden="true" /> Bukti transfer
			</Button>
		{/if}
	{/if}
</section>
