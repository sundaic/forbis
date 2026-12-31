<script lang="ts">
	import { ImageOff, Minus, Plus, Trash2 } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';

	let {
		item
	}: {
		item: {
			slug: string;
			name: string;
			image: string | null;
			price: number;
			priceIsFrom: boolean;
			orderable: boolean;
			available: boolean;
			qty: number;
		};
	} = $props();

	const step = 'size-11 rounded-full bg-card';
</script>

<div class="flex gap-3">
	<div
		class="flex size-20 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-muted text-muted-foreground"
	>
		{#if item.image}
			<img src={item.image} alt="" width="80" height="80" class="size-full object-cover" />
		{:else}
			<ImageOff class="size-6" aria-hidden="true" />
		{/if}
	</div>
	<div class="min-w-0 flex-1">
		<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
		<a href="/produk/{item.slug}" class="line-clamp-2 font-semibold hover:text-primary">
			{item.name}
		</a>
		<p class="font-bold text-primary tabular-nums">
			{#if item.priceIsFrom}<span class="mr-1 text-xs font-medium">Mulai</span>{/if}{formatRupiah(
				item.price
			)}
		</p>
		{#if !item.orderable}
			<p class="text-sm font-semibold text-destructive">
				{item.available ? 'Toko sedang tidak menerima pesanan' : 'Stok habis'}
			</p>
		{/if}
		<div class="mt-2 flex flex-wrap items-center justify-between gap-2">
			<form method="POST" action="?/ubah" {@attach enhance(busy)} class="flex items-center gap-1">
				<input type="hidden" name="slug" value={item.slug} />
				<!-- Enter in the number field must save it, not press "minus". -->
				<button type="submit" class="sr-only" tabindex="-1" aria-hidden="true">Simpan</button>
				<Button
					type="submit"
					variant="outline"
					name="step"
					value="-1"
					disabled={item.qty <= 1}
					aria-label="Kurangi {item.name}"
					class={step}
				>
					<Minus aria-hidden="true" />
				</Button>
				<input
					name="qty"
					type="number"
					inputmode="numeric"
					min="1"
					max="99"
					value={item.qty}
					aria-label="Jumlah {item.name}"
					onchange={(event) => event.currentTarget.form?.requestSubmit()}
					class="h-11 w-16 rounded-lg border border-input bg-card text-center text-base tabular-nums"
				/>
				<Button
					type="submit"
					variant="outline"
					name="step"
					value="1"
					disabled={item.qty >= 99}
					aria-label="Tambah {item.name}"
					class={step}
				>
					<Plus aria-hidden="true" />
				</Button>
				<noscript>
					<Button type="submit" variant="link" class="min-h-11">Ubah</Button>
				</noscript>
			</form>
			<form method="POST" action="?/hapus" {@attach enhance(busy)}>
				<input type="hidden" name="slug" value={item.slug} />
				<Button type="submit" variant="ghost" class="min-h-11 rounded-full text-destructive">
					<Trash2 aria-hidden="true" />
					Hapus<span class="sr-only"> {item.name}</span>
				</Button>
			</form>
		</div>
	</div>
</div>
