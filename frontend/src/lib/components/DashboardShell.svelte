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
		class="mb-2 sm:mb-4 lg:sticky lg:top-28 lg:mb-0 lg:max-h-[calc(100dvh-8rem)] lg:overflow-y-auto lg:rounded-3xl lg:border lg:bg-card lg:p-2.5 lg:shadow-sm lg:shadow-primary/10"
	>
		<p
			class="panel-brand pattern-stars mb-2 hidden overflow-hidden rounded-2xl px-4 py-3 text-sm font-extrabold lg:block"
		>
			{label}
		</p>
		<ul
			{@attach (list: HTMLElement) => {
				const link = list.querySelector<HTMLElement>(`a[href="${current}"]`);
				if (link) list.scrollLeft = link.offsetLeft - (list.clientWidth - link.offsetWidth) / 2;
			}}
			class="relative flex [scrollbar-width:none] gap-1.5 overflow-x-auto py-0.5 lg:flex-col lg:gap-1"
		>
			{#each items as item (item.href)}
				{const active = $derived(current === item.href)}
				<li class="shrink-0">
					<a
						href={item.href}
						aria-current={active ? 'page' : undefined}
						class={[
							'group flex min-h-10 items-center gap-1.5 rounded-full border px-3 text-xs font-semibold whitespace-nowrap transition-colors sm:min-h-11 sm:gap-2 sm:text-sm lg:rounded-2xl lg:border-transparent lg:px-2',
							active
								? 'flat border-primary bg-primary text-primary-foreground shadow-md shadow-primary/25'
								: 'bg-card text-muted-foreground hover:bg-muted hover:text-foreground'
						]}
					>
						<span
							class={[
								'flex items-center justify-center lg:size-8 lg:rounded-full',
								active
									? 'lg:bg-primary-foreground/15'
									: 'text-primary lg:bg-primary/10 lg:group-hover:bg-card'
							]}
						>
							<item.icon class="size-4" />
						</span>
						{item.label}
					</a>
				</li>
			{/each}
		</ul>
	</nav>
	<div class="min-w-0">{@render children()}</div>
</div>
