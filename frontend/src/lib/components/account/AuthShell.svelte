<!-- Brand panel beside the form on large screens; just the card on phones. -->
<script lang="ts">
	import { HandHeart, ShieldCheck, Store } from '@lucide/svelte';
	import type { Snippet } from 'svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';

	let { children }: { children: Snippet } = $props();

	const points = [
		{ icon: Store, text: 'Belanja produk dan jasa usaha alumni pesantren' },
		{ icon: HandHeart, text: '5% dari setiap transaksi disalurkan sebagai infaq' },
		{ icon: ShieldCheck, text: 'Tanpa password: cukup kode sekali pakai lewat email' }
	];
</script>

<!-- The cast greets phone visitors from just above the form. -->
<div class="-mb-2 flex items-end justify-center lg:hidden">
	<Mascot pose="santri-wave" class="pop-in size-20 sm:size-32" />
	<Mascot pose="santriwati-wave" class="pop-in -ml-3 size-20 sm:size-32" />
</div>
<div
	class="mx-auto grid max-w-5xl grid-cols-1 overflow-hidden rounded-3xl lg:grid-cols-[5fr_6fr] lg:border lg:bg-card lg:shadow-xl lg:shadow-primary/10"
>
	<aside class="panel-brand pattern-stars hidden flex-col justify-between gap-8 p-10 pb-0 lg:flex">
		<p class="rise text-3xl leading-tight font-extrabold">
			Berkah berniaga bersama <span class="text-[#f5e6b3]">keluarga pesantren</span>.
		</p>
		<ul class="flex flex-col gap-4">
			{#each points as point (point.text)}
				<li class="flex items-start gap-3">
					<span class="rounded-full bg-white/10 p-2.5" aria-hidden="true">
						<point.icon class="size-5" />
					</span>
					<span class="pt-1.5 text-sm">{point.text}</span>
				</li>
			{/each}
		</ul>
		<div class="flex items-end justify-center">
			<Mascot pose="santri-wave" class="pop-in -mb-3 size-40" />
			<Mascot pose="santriwati-cheer" class="pop-in -mb-3 -ml-4 size-40" />
		</div>
	</aside>
	<div
		class="rounded-3xl border bg-card p-4 shadow-lg shadow-primary/5 sm:p-8 lg:rounded-none lg:border-0 lg:p-10 lg:shadow-none"
	>
		{@render children()}
	</div>
</div>
