<script lang="ts">
	import './layout.css';
	import { onNavigate } from '$app/navigation';
	import favicon from '#lib/assets/favicon.svg';
	import BottomNav from '#lib/components/BottomNav.svelte';
	import SiteFooter from '#lib/components/SiteFooter.svelte';
	import { tiltCards } from '#lib/tilt.js';
	import { onMount } from 'svelte';
	import NavigationProgress from '#lib/components/NavigationProgress.svelte';
	import SiteHeader from '#lib/components/SiteHeader.svelte';
	import Toaster from '#lib/components/Toaster.svelte';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	onMount(tiltCards);

	// Cross-fades between pages where the browser can; elsewhere the page just changes.
	onNavigate((navigation) => {
		if (
			!document.startViewTransition ||
			navigation.from?.url.pathname === navigation.to?.url.pathname
		)
			return;
		if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		return new Promise((resolve) => {
			document.startViewTransition(async () => {
				resolve();
				await navigation.complete;
			});
		});
	});
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<a
	href="#konten"
	class="sr-only rounded-lg bg-primary text-primary-foreground focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:p-3"
>
	Lewati ke konten
</a>

<NavigationProgress />

<SiteHeader user={data.user} cartCount={data.cartCount} />

{#if data.maintenance}
	<p class="bg-warning px-4 py-2 text-center text-sm font-semibold text-warning-foreground">
		Forbis sedang dalam perbaikan. Transaksi sementara dijeda.
	</p>
{:else if data.sandbox}
	<p
		class="bg-warning px-3 py-0.5 text-center text-[0.7rem] font-semibold text-warning-foreground sm:py-1 sm:text-xs"
	>
		Mode uji coba: jangan kirim uang sungguhan.
	</p>
{/if}

<main id="konten" class="mx-auto min-h-[60dvh] max-w-7xl px-3 py-3 sm:px-4 sm:py-6">
	{@render children()}
</main>

<SiteFooter />
<BottomNav cartCount={data.cartCount} />
<Toaster />
