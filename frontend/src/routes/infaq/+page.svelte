<script lang="ts">
	import { FileText, HandHeart, Hourglass } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const rest = $derived([
		{ icon: HandHeart, label: 'Sudah disalurkan', amount: data.infaq.disbursed },
		{ icon: Hourglass, label: 'Menunggu disalurkan', amount: data.infaq.balance }
	]);
	const share = $derived(
		data.infaq.collected > 0
			? Math.min(100, Math.round((data.infaq.disbursed / data.infaq.collected) * 100))
			: 0
	);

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

<section
	aria-label="Ringkasan infaq"
	class="panel-brand pattern-stars relative overflow-hidden rounded-2xl p-4 sm:rounded-3xl sm:p-8"
>
	<Mascot
		pose="ustadz-point"
		class="pop-in absolute top-0 right-0 size-24 sm:top-2 sm:right-4 sm:size-52"
	/>
	<dl>
		<div class="rise min-h-20 pr-20 sm:min-h-32 sm:pr-56">
			<dt class="text-sm font-medium text-primary-foreground/85">Terkumpul</dt>
			<dd
				class="mt-1 text-[clamp(1.5rem,0.5rem+5vw,3.75rem)] leading-tight font-extrabold break-words tabular-nums"
			>
				{formatRupiah(data.infaq.collected)}
			</dd>
		</div>
		<div class="mt-2 grid grid-cols-2 gap-2 sm:gap-3">
			{#each rest as item (item.label)}
				<div class="rounded-xl bg-card p-3 text-card-foreground sm:rounded-2xl sm:p-4">
					<dt class="flex items-center gap-2 text-xs text-muted-foreground sm:text-sm">
						<span
							class="hidden rounded-full bg-primary/10 p-2 text-primary sm:inline-flex"
							aria-hidden="true"
						>
							<item.icon class="size-4" />
						</span>
						{item.label}
					</dt>
					<dd class="mt-1 text-base font-bold break-words tabular-nums sm:text-2xl">
						{formatRupiah(item.amount)}
					</dd>
				</div>
			{/each}
		</div>
	</dl>
	{#if data.infaq.collected > 0}
		<div class="mt-3 sm:mt-4">
			<div class="h-2.5 overflow-hidden rounded-full bg-white/20" aria-hidden="true">
				<div class="h-full rounded-full bg-gold" style:width="{share}%"></div>
			</div>
			<p class="mt-1 text-xs font-semibold">{share}% sudah disalurkan</p>
		</div>
	{/if}
</section>

<section aria-labelledby="penyaluran" class="mt-6 sm:mt-10">
	<h2 id="penyaluran" class="title-accent mb-3 text-lg font-bold">Penyaluran</h2>
	{#if data.infaq.disbursements.length}
		<ol class="ml-2 flex flex-col gap-3 border-l-2 border-primary/25 pl-5 sm:ml-3 sm:pl-8">
			{#each data.infaq.disbursements as item (item.id)}
				<li
					class="reveal relative flex flex-col gap-2 rounded-2xl border bg-card p-4 shadow-sm sm:p-6 md:flex-row md:justify-between md:gap-6"
				>
					<span
						class="absolute top-5 -left-[1.8rem] size-3.5 rounded-full border-2 border-background bg-gold sm:-left-[2.55rem]"
						aria-hidden="true"
					></span>
					<div class="min-w-0">
						<p class="text-sm text-muted-foreground">{formatWib(item.created_at)}</p>
						<p class="text-xl font-extrabold text-primary tabular-nums sm:text-2xl">
							{formatRupiah(item.amount)}
						</p>
						<p class="font-semibold">{item.recipient}</p>
						{#if item.note}<p class="mt-1 text-sm whitespace-pre-line">{item.note}</p>{/if}
					</div>
					<!-- A file served by our own endpoint, not a page. -->
					<!-- eslint-disable svelte/no-navigation-without-resolve -->
					<a
						href="/infaq/bukti/{item.id}"
						target="_blank"
						rel="noopener"
						class="flex shrink-0 flex-col gap-2 text-sm font-semibold text-primary md:w-56"
					>
						<img
							{@attach hideIfNotImage}
							src="/infaq/bukti/{item.id}"
							alt=""
							loading="lazy"
							class="h-40 w-full rounded-xl border bg-muted object-contain"
						/>
						<span class="flex min-h-11 items-center gap-1.5">
							<FileText class="size-4" aria-hidden="true" />
							Lihat bukti<span class="sr-only"> penyaluran ke {item.recipient}</span>
						</span>
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				</li>
			{/each}
		</ol>
		<Pagination meta={data.meta} />
	{:else}
		<Empty
			mascot="santriwati-wave"
			title="Belum ada penyaluran"
			description="Setiap penyaluran akan tampil di sini lengkap dengan buktinya."
		/>
	{/if}
</section>
