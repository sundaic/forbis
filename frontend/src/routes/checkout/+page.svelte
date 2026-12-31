<script lang="ts">
	import { MapPin, Store, Truck, Wrench } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import OrderItems from '#lib/components/buyer/OrderItems.svelte';
	import Steps from '#lib/components/buyer/Steps.svelte';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const METHODS = [
		{ value: 'kurir', label: 'Diantar kurir', hint: 'Ongkir ditentukan penjual', icon: Truck },
		{ value: 'ambil', label: 'Ambil sendiri', hint: 'Tanpa ongkir', icon: Store },
		{ value: 'jasa', label: 'Layanan jasa', hint: 'Dikerjakan penjual', icon: Wrench }
	];

	const business = $derived(data.items[0]?.business);
	const methods = $derived(
		data.items.every((item) => item.kind === 'jasa')
			? METHODS.filter((method) => method.value === 'jasa')
			: METHODS.filter(
					(method) => method.value !== 'jasa' || data.items.some((item) => item.kind === 'jasa')
				)
	);
	let chosen = $state<string>();
	const method = $derived(chosen ?? form?.values?.delivery_method ?? methods[0]?.value);
	const subtotal = $derived(data.items.reduce((sum, item) => sum + item.price * item.qty, 0));
	const soldOut = $derived(data.items.filter((item) => !item.available));
	const card = 'rounded-2xl border bg-card p-3 shadow-sm sm:rounded-3xl sm:p-6';
	const blocked = $derived(soldOut.length > 0 || !business?.orderable);
</script>

<BackLink href="/keranjang" label="Kembali ke keranjang" />
<PageHeader title="Checkout" noindex />

{#if !business}
	<Empty
		title="Tidak ada barang untuk dipesan"
		description="Barang dari usaha ini sudah tidak ada di keranjangmu."
		mascot="santri-think"
	>
		<Button class="h-11 px-4" href="/keranjang">Buka keranjang</Button>
		<Button variant="outline" class="h-11 px-4" href="/pesanan">Lihat pesananku</Button>
	</Empty>
{:else}
	<Steps current={1} />
	<form
		method="POST"
		{@attach enhance(busy)}
		class="flex flex-col gap-3 sm:gap-4 lg:grid lg:grid-cols-[1fr_24rem] lg:items-start max-sm:[&_:is(input,textarea)]:scroll-mb-32"
	>
		<input type="hidden" name="client_key" value={form?.values?.client_key ?? data.clientKey} />
		{#each data.items as item (item.id)}
			<input type="hidden" name="item" value="{item.id}:{item.qty}:{item.slug}" />
		{/each}

		<div class="space-y-3 sm:space-y-4">
			<fieldset class={card}>
				<legend class="float-left mb-3 w-full font-bold">Cara terima pesanan</legend>
				<div class="clear-both grid grid-cols-1 gap-3 sm:grid-cols-2">
					{#each methods as option (option.value)}
						<label
							class="flex cursor-pointer items-center gap-3 rounded-2xl border-2 p-3 transition-colors has-checked:border-primary has-checked:bg-primary/5 has-focus-visible:ring-3 has-focus-visible:ring-ring/30"
						>
							<input
								type="radio"
								name="delivery_method"
								value={option.value}
								checked={method === option.value}
								onchange={() => (chosen = option.value)}
								required
								class="size-5 accent-primary"
							/>
							<option.icon class="size-5 shrink-0 text-primary" aria-hidden="true" />
							<span>
								<span class="block text-sm font-semibold">{option.label}</span>
								<span class="block text-xs text-muted-foreground">{option.hint}</span>
							</span>
						</label>
					{/each}
				</div>
				{#if form?.errors?.delivery_method}
					<p class="mt-2 text-sm font-medium text-destructive">{form.errors.delivery_method}</p>
				{/if}
			</fieldset>

			<section class="{card} space-y-4">
				<h2 class="flex items-center gap-2 font-bold">
					<MapPin class="size-5 text-primary" aria-hidden="true" /> Data penerima
				</h2>
				<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
					<Field
						name="recipient_name"
						label="Nama penerima"
						value={form?.values?.recipient_name ?? data.recipient.name}
						error={form?.errors?.recipient_name}
						required
						minlength={2}
						maxlength={100}
						autocomplete="name"
					/>
					<Field
						name="recipient_phone"
						label="Nomor HP"
						type="tel"
						value={form?.values?.recipient_phone ?? data.recipient.phone}
						error={form?.errors?.recipient_phone}
						required
						maxlength={20}
						autocomplete="tel"
					/>
				</div>
				<Field
					name="address"
					label="Alamat lengkap"
					hint="Wajib diisi kalau diantar kurir."
					optional={false}
					multiline
					rows={3}
					value={form?.values?.address ?? data.recipient.address}
					error={form?.errors?.address}
					required={chosen ? chosen === 'kurir' : undefined}
					minlength={5}
					maxlength={500}
				/>
				<Field
					name="note"
					label="Catatan untuk penjual"
					multiline
					rows={2}
					value={form?.values?.note}
					error={form?.errors?.note}
					maxlength={500}
				/>
			</section>
		</div>

		<aside class="{card} space-y-4 lg:sticky lg:top-24">
			<h2 class="flex items-center gap-2 font-bold">
				<Store class="size-5 text-primary" aria-hidden="true" />
				{business.name}
			</h2>
			<OrderItems items={data.items} {subtotal} shipping={method === 'kurir' ? null : 0} />
			{#if data.missing}
				<p class="rounded-lg bg-warning p-3 text-sm text-warning-foreground">
					Ada barang di keranjang yang sudah tidak tersedia, jadi tidak ikut dipesan.
				</p>
			{/if}
			{#if soldOut.length}
				<p class="rounded-lg bg-warning p-3 text-sm text-warning-foreground">
					Stok habis: {soldOut.map((item) => item.name).join(', ')}. Hapus dulu dari keranjang.
				</p>
			{:else if !business.orderable}
				<p class="rounded-lg bg-warning p-3 text-sm text-warning-foreground">
					Usaha ini sedang tidak menerima pesanan.
				</p>
			{/if}
			<FormMessage message={form?.message} />
			<Button
				type="submit"
				class="h-12 w-full text-base font-bold max-sm:hidden"
				disabled={blocked}
			>
				Kirim pesanan
			</Button>
			<p class="text-center text-xs text-muted-foreground">
				Belum perlu bayar. Penjual mengirim harga akhir dulu, kamu yang memutuskan.
			</p>
		</aside>

		<div
			class="sticky bottom-[calc(3.5rem+env(safe-area-inset-bottom))] z-10 -mx-3 flex items-center gap-3 border-t bg-card px-3 py-2 sm:hidden"
		>
			<div class="min-w-0 flex-1">
				<p class="text-xs text-muted-foreground">
					{method === 'kurir' ? 'Perkiraan total' : 'Total'}
				</p>
				<p class="font-extrabold text-primary tabular-nums">{formatRupiah(subtotal)}</p>
			</div>
			<Button type="submit" class="h-11 px-5 font-bold" disabled={blocked}>Kirim pesanan</Button>
		</div>
	</form>
{/if}
