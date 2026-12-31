<!-- Item lines and the money breakdown of an order (or of a cart about to become one). -->
<script lang="ts">
	import { formatRupiah } from '#lib/format.js';

	let {
		items,
		subtotal,
		shipping,
		infaq = 0
	}: {
		items: readonly { name: string; price: number; qty: number }[];
		subtotal: number;
		/** null: the seller has not named the shipping cost yet. */
		shipping: number | null;
		infaq?: number;
	} = $props();
</script>

<ul class="divide-y">
	{#each items as item, index (index)}
		<li class="flex items-start justify-between gap-3 py-3 first:pt-0">
			<div class="min-w-0">
				<p class="font-semibold">{item.name}</p>
				<p class="text-sm text-muted-foreground tabular-nums">
					{item.qty} × {formatRupiah(item.price)}
				</p>
			</div>
			<p class="shrink-0 font-semibold tabular-nums">{formatRupiah(item.price * item.qty)}</p>
		</li>
	{/each}
</ul>
<dl class="mt-1 space-y-2 border-t pt-3 text-sm">
	<div class="flex justify-between gap-3">
		<dt class="text-muted-foreground">Subtotal barang</dt>
		<dd class="tabular-nums">{formatRupiah(subtotal)}</dd>
	</div>
	<div class="flex justify-between gap-3">
		<dt class="text-muted-foreground">Ongkir</dt>
		<dd class="text-right tabular-nums">
			{shipping === null ? 'Ditentukan penjual' : formatRupiah(shipping)}
		</dd>
	</div>
	<div class="flex items-baseline justify-between gap-3 border-t pt-2">
		<dt class="font-bold">{shipping === null ? 'Perkiraan total' : 'Total'}</dt>
		<dd class="text-xl font-bold text-primary tabular-nums">
			{formatRupiah(subtotal + (shipping ?? 0))}
		</dd>
	</div>
</dl>
{#if infaq > 0}
	<p class="mt-2 text-xs text-muted-foreground">
		Termasuk infaq 5% sesuai perjanjian mitra ({formatRupiah(infaq)}), tidak menambah bayaranmu.
	</p>
{/if}
