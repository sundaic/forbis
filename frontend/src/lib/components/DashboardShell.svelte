<!-- Sidebar on large screens, a scrolling tab row on small ones. Used by /toko and /admin. -->
<script lang="ts">
	import type { Component, Snippet } from 'svelte';
	import { page } from '$app/state';

	let {
		label,
		items,
		children
	}: {
		label: string;
		items: readonly { href: string; label: string; icon: Component<{ class?: string }> }[];
		children: Snippet;
	} = $props();

	// The longest matching path wins, so "/toko" is not highlighted on "/toko/produk".
	const current = $derived(
		items
			.filter(
				(item) => page.url.pathname === item.href || page.url.pathname.startsWith(`${item.href}/`)
			)
			.sort((a, b) => b.href.length - a.href.length)[0]?.href
	);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- route contract: docs/frontend.md -->

<div class="lg:grid lg:grid-cols-[15rem_1fr] lg:items-start lg:gap-6">
	<nav
		aria-label={label}
		class="mb-2 sm:mb-4 lg:sticky lg:top-28 lg:mb-0 lg:max-h-[calc(100dvh-8rem)] lg:overflow-y-auto lg:rounded-2xl lg:border lg:bg-card lg:p-3"
	>
		<p class="hidden px-3 pt-1 pb-2 text-xs font-bold text-muted-foreground uppercase lg:block">
			{label}
		</p>
		<ul
			{@attach (list: HTMLElement) => {
				const link = list.querySelector<HTMLElement>(`a[href="${current}"]`);
				if (link) list.scrollLeft = link.offsetLeft - (list.clientWidth - link.offsetWidth) / 2;
			}}
			class="relative flex [scrollbar-width:none] gap-1 overflow-x-auto lg:flex-col"
		>
			{#each items as item (item.href)}
				<li class="shrink-0">
					<a
						href={item.href}
						aria-current={current === item.href ? 'page' : undefined}
						class={[
							'flex min-h-10 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium whitespace-nowrap sm:min-h-11 sm:gap-2 sm:px-3 sm:text-sm',
							current === item.href
								? 'bg-primary text-primary-foreground'
								: 'text-muted-foreground hover:bg-muted hover:text-foreground'
						]}
					>
						<item.icon class="size-4" />
						{item.label}
					</a>
				</li>
			{/each}
		</ul>
	</nav>
	<div class="min-w-0">{@render children()}</div>
</div>
