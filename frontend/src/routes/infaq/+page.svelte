<script lang="ts">
	import { FileText, HandHeart } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const totals = $derived([
		['Terkumpul', data.infaq.collected],
		['Sudah disalurkan', data.infaq.disbursed],
		['Menunggu disalurkan', data.infaq.balance]
	] as const);

	// Proofs are photos or PDFs: a PDF cannot be previewed, so its broken image is removed.
	const hideIfNotImage = (img: HTMLImageElement) => {
		const hide = () => (img.hidden = true);
		if (img.complete && !img.naturalWidth) hide();
		img.addEventListener('error', hide);
		return () => img.removeEventListener('error', hide);
	};
</script>

<svelte:head>
	<meta name="description" content="Laporan terbuka infaq dari transaksi di Forbis." />
</svelte:head>

<PageHeader
	title="Laporan infaq"
	description="{data.ratePercent}% dari nilai setiap pesanan selesai disalurkan sebagai infaq. Harga yang dibayar pembeli tidak bertambah."
/>

<dl class="grid grid-cols-1 gap-3 sm:grid-cols-3">
	{#each totals as [label, amount], index (label)}
		<div
			class={[
				'rounded-2xl border p-5',
				index ? 'bg-card' : 'pattern-stars bg-primary text-primary-foreground'
			]}
		>
			<dt class="text-sm font-medium">{label}</dt>
			<dd class="mt-1 text-2xl font-bold tabular-nums">{formatRupiah(amount)}</dd>
		</div>
	{/each}
</dl>

<section aria-labelledby="penyaluran" class="mt-8">
	<h2 id="penyaluran" class="mb-3 text-lg font-bold">Penyaluran</h2>
	{#if data.infaq.disbursements.length}
		<ul class="grid grid-cols-1 gap-3 md:grid-cols-2">
			{#each data.infaq.disbursements as item (item.id)}
				<li class="flex flex-col gap-2 rounded-2xl border bg-card p-4 sm:p-6">
					<p class="text-xl font-bold text-primary tabular-nums">{formatRupiah(item.amount)}</p>
					<p class="font-semibold">{item.recipient}</p>
					<p class="text-sm text-muted-foreground">{formatWib(item.created_at)}</p>
					{#if item.note}<p class="text-sm whitespace-pre-line">{item.note}</p>{/if}
					<!-- A file served by our own endpoint, not a page. -->
					<!-- eslint-disable svelte/no-navigation-without-resolve -->
					<a
						href="/infaq/bukti/{item.id}"
						target="_blank"
						rel="noopener"
						class="mt-auto flex flex-col gap-2 text-sm font-semibold text-primary"
					>
						<img
							{@attach hideIfNotImage}
							src="/infaq/bukti/{item.id}"
							alt=""
							loading="lazy"
							class="h-48 w-full rounded-xl border bg-muted object-contain"
						/>
						<span class="flex min-h-11 items-center gap-1.5">
							<FileText class="size-4" aria-hidden="true" />
							Lihat bukti<span class="sr-only"> penyaluran ke {item.recipient}</span>
						</span>
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				</li>
			{/each}
		</ul>
		<Pagination meta={data.meta} />
	{:else}
		<Empty
			icon={HandHeart}
			title="Belum ada penyaluran"
			description="Setiap penyaluran akan tampil di sini lengkap dengan buktinya."
		/>
	{/if}
</section>
