<!-- Where the buyer is on the way from cart to payment. -->
<script lang="ts">
	import { Check } from '@lucide/svelte';

	let { current }: { current: number } = $props();

	const STEPS = ['Keranjang', 'Checkout', 'Penawaran', 'Bayar'];
</script>

<ol class="mb-3 grid grid-cols-4 sm:mb-5" aria-label="Langkah pemesanan">
	{#each STEPS as label, index (label)}
		<li
			class="relative flex flex-col items-center gap-1 text-center"
			aria-current={index === current ? 'step' : undefined}
		>
			{#if index}
				<span
					class={[
						'absolute top-3 right-[calc(50%+1rem)] left-[calc(-50%+1rem)] h-0.5 rounded-full',
						index <= current ? 'bg-primary' : 'bg-border'
					]}
					aria-hidden="true"
				></span>
			{/if}
			<span
				class={[
					'flex size-6.5 items-center justify-center rounded-full border-2 text-xs font-bold',
					index < current
						? 'border-primary bg-primary text-primary-foreground'
						: index === current
							? 'border-primary bg-card text-primary ring-4 ring-ring/15'
							: 'border-border bg-card text-muted-foreground'
				]}
				aria-hidden="true"
			>
				{#if index < current}<Check class="size-3.5" />{:else}{index + 1}{/if}
			</span>
			<span
				class={[
					'text-[0.7rem] sm:text-xs',
					index === current ? 'font-bold text-primary' : 'text-muted-foreground'
				]}
			>
				{label}
				{#if index < current}<span class="sr-only">(sudah)</span>{/if}
			</span>
		</li>
	{/each}
</ol>
