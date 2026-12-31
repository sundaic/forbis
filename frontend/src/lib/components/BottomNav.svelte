<script lang="ts">
	import { House, LayoutGrid, ReceiptText, ShoppingCart, UserRound } from '@lucide/svelte';
	import { page } from '$app/state';

	let { cartCount }: { cartCount: number } = $props();

	const items = [
		{ href: '/', label: 'Beranda', icon: House },
		{ href: '/katalog', label: 'Katalog', icon: LayoutGrid },
		{ href: '/keranjang', label: 'Keranjang', icon: ShoppingCart },
		{ href: '/pesanan', label: 'Pesanan', icon: ReceiptText },
		{ href: '/akun', label: 'Akun', icon: UserRound }
	];
	const active = (href: string) =>
		href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- route contract: docs/frontend.md -->

<!-- Room for the fixed bar, so it never covers the footer. -->
<div class="h-[calc(3.5rem+env(safe-area-inset-bottom))] sm:hidden"></div>
<nav
	aria-label="Utama"
	class="fixed inset-x-0 bottom-0 z-30 border-t bg-card pb-[env(safe-area-inset-bottom)] sm:hidden"
>
	<ul class="grid grid-cols-5">
		{#each items as item (item.href)}
			<li>
				<a
					href={item.href}
					aria-current={active(item.href) ? 'page' : undefined}
					class={[
						'relative flex min-h-14 flex-col items-center justify-center gap-0.5 text-[0.7rem] font-medium',
						active(item.href) ? 'text-primary' : 'text-muted-foreground'
					]}
				>
					<item.icon class="size-5" aria-hidden="true" />
					{item.label}
					{#if item.href === '/keranjang' && cartCount}
						<span
							class="absolute top-1 left-1/2 ml-1.5 min-w-4 rounded-full bg-gold px-1 text-center text-[0.65rem] font-bold text-foreground"
						>
							{cartCount}
						</span>
					{/if}
				</a>
			</li>
		{/each}
	</ul>
</nav>
