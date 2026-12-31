<!-- Sellers whose balance can be paid out now, each with its payout form. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import type { EligibleOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';
	import Fold from './Fold.svelte';
	import Records from './Records.svelte';

	type Item = EligibleOut & { id: number };

	let { items }: { items: EligibleOut[] } = $props();

	const rows: Item[] = $derived(items.map((item) => ({ ...item, id: item.business_id })));
</script>

<Records
	items={rows}
	empty="Tidak ada saldo yang siap dicairkan"
	row={(item: Item) => ({
		title: item.name ?? `Usaha #${item.business_id}`,
		amount: item.balance,
		lines: [
			`Usaha #${item.business_id} · ${item.bank_name} ${item.bank_account} a.n. ${item.bank_holder}`,
			item.holder_mismatch && 'Perhatian: nama rekening beda dengan nama di KTP',
			`Perkiraan biaya transfer ${formatRupiah(item.bank_fee_estimate)}`
		]
	})}
>
	{#snippet actions(item: Item)}
		<Fold title="Cairkan">
			<form
				method="post"
				action="?/create"
				{@attach enhance(busy)}
				class="grid grid-cols-1 gap-3 sm:grid-cols-2"
			>
				<input type="hidden" name="business_id" value={item.business_id} />
				<input type="hidden" name="name" value={item.name ?? `Usaha #${item.business_id}`} />
				<input
					type="hidden"
					name="destination"
					value="{item.bank_name} {item.bank_account} a.n. {item.bank_holder}"
				/>
				<Field
					id="amount-{item.business_id}"
					name="amount"
					label="Nominal ditransfer (Rp)"
					type="number"
					min="1"
					max={item.balance}
					value={item.balance - item.bank_fee_estimate}
					required
				/>
				<Field
					id="fee-{item.business_id}"
					name="bank_fee"
					label="Biaya transfer (Rp)"
					type="number"
					min="0"
					value={item.bank_fee_estimate}
					required
				/>
				<Button type="submit" class="min-h-11 justify-self-start px-5">Lanjut periksa</Button>
			</form>
		</Fold>
	{/snippet}
</Records>
