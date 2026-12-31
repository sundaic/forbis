<!-- A titled card; every admin detail block uses it, so they all look alike. -->
<script lang="ts">
	import type { Component, Snippet } from 'svelte';
	import type { ClassValue } from 'svelte/elements';

	let {
		title,
		icon: Icon,
		class: className,
		children
	}: {
		title: string;
		icon: Component<{ class?: string }>;
		class?: ClassValue;
		children: Snippet;
	} = $props();

	const id = $props.id();
</script>

<section
	aria-labelledby={id}
	class={['min-w-0 rounded-2xl border bg-card p-3 shadow-sm sm:p-5', className]}
>
	<h2 {id} class="mb-3 flex items-center gap-2 text-base font-bold sm:text-lg">
		<span class="rounded-lg bg-primary/10 p-1.5 text-primary" aria-hidden="true">
			<Icon class="size-4" />
		</span>
		{title}
	</h2>
	{@render children()}
</section>
