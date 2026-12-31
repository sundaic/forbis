<!-- Quantity and the two ways to buy. On phones the buttons stick above the bottom bar. -->
<script lang="ts">
	import { ShoppingCart } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';

	let {
		orderable,
		available,
		message,
		added
	}: { orderable: boolean; available: boolean; message?: string; added?: boolean } = $props();
</script>

<form method="POST" action="?/tambah" {@attach enhance(busy)} class="flex flex-col gap-3">
	<FormMessage {message} />
	{#if added}
		<div class="flex flex-wrap items-center gap-x-3" role="status">
			<p class="text-sm font-semibold text-primary">Sudah masuk keranjang.</p>
			<Button variant="link" href="/keranjang" class="min-h-11 px-0">Lihat keranjang</Button>
		</div>
	{/if}
	{#if orderable}
		<div class="flex items-center gap-3">
			<label for="qty" class="text-sm font-semibold">Jumlah</label>
			<input
				id="qty"
				name="qty"
				type="number"
				inputmode="numeric"
				min="1"
				max="99"
				value="1"
				required
				class="min-h-11 w-24 rounded-lg border border-input bg-card px-3 text-base tabular-nums outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/30"
			/>
		</div>
		<!-- data-buybar: the footer leaves room under these fixed buttons. -->
		<div
			data-buybar
			class="fixed inset-x-0 bottom-[calc(3.5rem+env(safe-area-inset-bottom))] z-20 grid grid-cols-2 gap-2 border-t bg-card p-2 sm:static sm:border-0 sm:bg-transparent sm:p-0"
		>
			<Button
				type="submit"
				variant="outline"
				class="min-h-12 rounded-full border-primary bg-card text-primary"
			>
				<ShoppingCart aria-hidden="true" />
				<span class="max-sm:sr-only">Tambah ke keranjang</span>
				<span class="sm:hidden" aria-hidden="true">Keranjang</span>
			</Button>
			<Button type="submit" formaction="?/pesan" class="min-h-12 rounded-full">
				Pesan sekarang
			</Button>
		</div>
	{:else}
		<p class="rounded-lg bg-warning p-3 text-sm font-semibold text-warning-foreground">
			{available
				? 'Toko ini sedang tidak menerima pesanan. Coba lagi nanti.'
				: 'Stoknya sedang habis.'}
		</p>
	{/if}
</form>
