<script lang="ts">
	import Logo from '#lib/components/Logo.svelte';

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

<footer class="mt-6 border-t bg-card sm:mt-12">
	<div
		class="mx-auto grid max-w-7xl grid-cols-3 gap-x-3 gap-y-4 px-3 py-4 sm:gap-8 sm:px-4 sm:py-10 md:grid-cols-[1.4fr_1fr_1fr_1fr]"
	>
		<div class="col-span-3 hidden sm:block md:col-span-1">
			<Logo />
			<p class="mt-3 max-w-xs text-sm text-muted-foreground">
				Pasar usaha alumni pesantren. Akad jelas, penjual terverifikasi, dan sebagian jadi infaq.
			</p>
		</div>
		{#each columns as column (column.title)}
			<nav aria-label={column.title}>
				<p class="mb-1 text-xs font-bold sm:mb-2 sm:text-sm">{column.title}</p>
				<ul>
					{#each column.links as [href, label] (href)}
						<li>
							<a
								{href}
								class="block py-1.5 text-xs text-muted-foreground hover:text-primary sm:text-sm"
							>
								{label}
							</a>
						</li>
					{/each}
				</ul>
			</nav>
		{/each}
	</div>
	<p class="border-t px-4 py-2 text-center text-xs text-muted-foreground sm:py-4">© 2026 Forbis</p>
</footer>
