<script lang="ts">
	import { ChevronDown, Search, ShoppingCart, UserRound } from '@lucide/svelte';
	import { page } from '$app/state';
	import Logo from '#lib/components/Logo.svelte';

	let {
		user,
		cartCount
	}: { user: { name: string; role: string; hasBusiness: boolean } | null; cartCount: number } =
		$props();

	const shop = $derived(
		user?.hasBusiness
			? { href: '/toko', label: 'Toko saya' }
			: { href: '/toko/daftar', label: 'Buka toko' }
	);
	const menu = $derived([
		{ href: '/akun', label: 'Akun saya' },
		{ href: '/pesanan', label: 'Pesanan' },
		{ href: '/tiket', label: 'Tiket bantuan' },
		...(user && user.role === 'user' ? [shop] : []),
		...(user && user.role !== 'user' ? [{ href: '/admin', label: 'Panel admin' }] : [])
	]);
	const item = 'flex min-h-11 items-center rounded-lg px-3 text-sm font-medium hover:bg-muted';
</script>

<!-- Paths below belong to the route contract in docs/frontend.md. -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<div class="hidden bg-primary text-primary-foreground sm:block">
	<div class="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 text-xs">
		<p class="py-1.5">Setiap transaksi menyisihkan 5% untuk infaq.</p>
		<nav aria-label="Informasi">
			<ul class="flex">
				{#each [{ href: '/infaq', label: 'Laporan infaq' }, { href: '/cara-belanja', label: 'Cara belanja' }, shop, { href: '/bantuan', label: 'Bantuan' }] as link (link.href)}
					<li>
						<a href={link.href} class="block px-2.5 py-1.5 hover:underline">{link.label}</a>
					</li>
				{/each}
			</ul>
		</nav>
	</div>
</div>

<header
	class="site-header sticky top-0 z-30 border-b bg-card/90 pt-[env(safe-area-inset-top)] backdrop-blur-md"
>
	<div class="mx-auto flex max-w-7xl items-center gap-2 px-3 py-1.5 sm:gap-4 sm:px-4 sm:py-2.5">
		<a href="/" class="flex min-h-11 shrink-0 items-center"><Logo compact /></a>

		<form
			method="GET"
			action="/katalog"
			role="search"
			class="flex min-w-0 flex-1 items-center rounded-full border border-input bg-card focus-within:border-ring focus-within:ring-3 focus-within:ring-ring/30"
		>
			<label for="cari" class="sr-only">Cari produk atau jasa</label>
			<input
				id="cari"
				name="q"
				type="search"
				maxlength={100}
				value={page.url.pathname === '/katalog' ? (page.url.searchParams.get('q') ?? '') : ''}
				placeholder="Cari…"
				class="min-h-10 w-full min-w-0 rounded-full bg-transparent px-3 outline-none sm:min-h-11 sm:px-4"
			/>
			<button
				type="submit"
				aria-label="Cari"
				class="flat m-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground sm:m-1 sm:size-9"
			>
				<Search class="size-4" aria-hidden="true" />
			</button>
		</form>

		<div class="flex shrink-0 items-center sm:gap-1">
			<a
				href="/keranjang"
				class="relative flex size-10 items-center justify-center rounded-full hover:bg-muted"
				aria-label={`Keranjang, ${cartCount} produk`}
			>
				<ShoppingCart class="size-5" aria-hidden="true" />
				{#if cartCount}
					<span
						class="absolute top-1 right-0.5 min-w-4 rounded-full bg-gold px-1 text-center text-[0.65rem] font-bold text-foreground"
						aria-hidden="true"
					>
						{cartCount}
					</span>
				{/if}
			</a>

			{#if user}
				<!-- <details> opens without JavaScript; the key closes it after navigating. -->
				{#key page.url.pathname}
					<details class="relative hidden sm:block">
						<summary
							class="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-full px-3 text-sm font-semibold hover:bg-muted"
						>
							<UserRound class="size-5" aria-hidden="true" />
							<span class="max-w-28 truncate">{user.name.split(' ')[0]}</span>
							<ChevronDown class="size-4" aria-hidden="true" />
						</summary>
						<ul
							class="absolute right-0 z-40 mt-2 w-52 rounded-xl border bg-popover p-1.5 shadow-lg"
						>
							{#each menu as link (link.href)}
								<li><a href={link.href} class={item}>{link.label}</a></li>
							{/each}
							<li class="mt-1 border-t pt-1">
								<form method="POST" action="/keluar">
									<button type="submit" class={[item, 'w-full text-destructive']}>Keluar</button>
								</form>
							</li>
						</ul>
					</details>
				{/key}
			{:else}
				<a href="/masuk" class={[item, 'px-2 font-semibold text-primary sm:px-3']}>Masuk</a>
				<a
					href="/daftar"
					class="hidden min-h-11 items-center rounded-full bg-primary px-5 text-sm font-semibold text-primary-foreground sm:flex"
				>
					Daftar
				</a>
			{/if}
		</div>
	</div>
</header>
