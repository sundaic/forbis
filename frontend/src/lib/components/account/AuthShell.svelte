<!-- Brand panel beside the form on large screens; just the card on phones. -->
<script lang="ts">
	import { HandHeart, ShieldCheck, Store } from '@lucide/svelte';
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();

	const points = [
		{ icon: Store, text: 'Belanja produk dan jasa usaha alumni pesantren' },
		{ icon: HandHeart, text: '5% dari setiap transaksi disalurkan sebagai infaq' },
		{ icon: ShieldCheck, text: 'Tanpa password: cukup kode sekali pakai lewat email' }
	];
</script>

<div
	class="mx-auto grid max-w-5xl grid-cols-1 overflow-hidden rounded-3xl lg:grid-cols-[5fr_6fr] lg:border lg:bg-card lg:shadow-sm"
>
	<aside
		class="pattern-stars hidden flex-col justify-between gap-10 bg-primary p-10 text-primary-foreground lg:flex"
	>
		<p class="text-3xl leading-tight font-bold">
			Berkah berniaga bersama <span class="text-gold">keluarga pesantren</span>.
		</p>
		<ul class="flex flex-col gap-5">
			{#each points as point (point.text)}
				<li class="flex items-start gap-3">
					<span class="rounded-xl bg-white/10 p-2.5" aria-hidden="true">
						<point.icon class="size-5" />
					</span>
					<span class="pt-1.5 text-sm">{point.text}</span>
				</li>
			{/each}
		</ul>
		<p class="text-sm text-primary-foreground/80">Forbis, pasar usaha alumni pesantren.</p>
	</aside>
	<div class="rounded-2xl border bg-card p-4 sm:p-8 lg:rounded-none lg:border-0 lg:p-10">
		{@render children()}
	</div>
</div>
