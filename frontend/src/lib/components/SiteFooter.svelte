<script lang="ts">
	import Logo from '#lib/components/Logo.svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';

	const columns = [
		{
			title: 'Belanja',
			links: [
				['/katalog', 'Semua produk'],
				['/cara-belanja', 'Cara belanja'],
				['/pesanan', 'Lacak pesanan']
			]
		},
		{
			title: 'Jualan',
			links: [
				['/toko/daftar', 'Daftar jadi mitra'],
				['/toko', 'Pusat toko'],
				['/infaq', 'Laporan infaq']
			]
		},
		{
			title: 'Forbis',
			links: [
				['/tentang', 'Tentang kami'],
				['/bantuan', 'Bantuan'],
				['/syarat', 'Syarat & ketentuan'],
				['/privasi', 'Kebijakan privasi']
			]
		}
	];
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- route contract: docs/frontend.md -->

<footer class="panel-brand pattern-stars mt-6 overflow-hidden rounded-t-3xl sm:mt-12">
	<div
		class="mx-auto grid max-w-7xl grid-cols-3 gap-x-3 gap-y-3 px-3 pt-4 pb-3 sm:gap-8 sm:px-4 sm:pt-10 sm:pb-8 md:grid-cols-[1.4fr_1fr_1fr_1fr]"
	>
		<div class="col-span-3 hidden sm:block md:col-span-1">
			<div class="inline-block rounded-2xl bg-card px-4 py-2 text-foreground">
				<Logo />
			</div>
			<p class="mt-3 max-w-xs text-sm text-primary-foreground/85">
				Pasar usaha alumni pesantren. Akad jelas, penjual terverifikasi, dan sebagian jadi infaq.
			</p>
		</div>
		{#each columns as column (column.title)}
			<nav aria-label={column.title}>
				<p class="mb-1 text-xs font-extrabold text-[#f5e6b3] sm:mb-2 sm:text-sm">{column.title}</p>
				<ul>
					{#each column.links as [href, label] (href)}
						<li>
							<a
								{href}
								class="block py-1.5 text-xs text-primary-foreground/90 underline-offset-4 hover:text-white hover:underline focus-visible:outline-2 focus-visible:outline-white sm:text-sm"
							>
								{label}
							</a>
						</li>
					{/each}
				</ul>
			</nav>
		{/each}
	</div>
	<div class="border-t border-white/15 max-sm:in-[body:has([data-buybar])]:pb-16">
		<div class="mx-auto flex max-w-7xl items-end justify-between gap-2 px-3 sm:px-4">
			<Mascot pose="anak-dance" class="-mb-1 size-16 sm:size-28" />
			<p class="self-center py-3 text-center text-xs text-primary-foreground/85">© 2026 Forbis</p>
			<Mascot pose="annisa-cheer" class="-mb-1 size-16 sm:size-28" />
		</div>
	</div>
</footer>
