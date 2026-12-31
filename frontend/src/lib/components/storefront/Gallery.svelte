<!-- Swipeable strip; the thumbnails are plain anchors, so it works without JavaScript. -->
<script lang="ts">
	import { ImageOff } from '@lucide/svelte';

	let { images, name }: { images: string[]; name: string } = $props();
</script>

{#if images.length}
	<ul
		class="flex aspect-[4/3] snap-x snap-mandatory [scrollbar-width:none] overflow-x-auto rounded-2xl border bg-muted motion-safe:scroll-smooth sm:aspect-square"
		aria-label="Foto {name}"
	>
		{#each images as src, index (src)}
			<li id="foto-{index + 1}" class="size-full shrink-0 snap-center">
				<img
					{src}
					alt="{name}, foto {index + 1} dari {images.length}"
					width="800"
					height="800"
					loading={index ? 'lazy' : 'eager'}
					class="size-full object-cover sm:object-contain"
					style={index ? undefined : 'view-transition-name: foto-produk'}
				/>
			</li>
		{/each}
	</ul>
	{#if images.length > 1}
		<ul class="mt-1.5 flex gap-2 overflow-x-auto p-1 sm:mt-3">
			{#each images as src, index (src)}
				<li class="shrink-0">
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
					<a
						href="#foto-{index + 1}"
						data-sveltekit-noscroll
						data-sveltekit-replacestate
						class="block size-12 overflow-hidden rounded-xl border hover:border-primary sm:size-20"
					>
						<img
							{src}
							alt="Lihat foto {index + 1}"
							width="80"
							height="80"
							class="size-full object-cover"
						/>
					</a>
				</li>
			{/each}
		</ul>
	{/if}
{:else}
	<div
		class="flex aspect-square flex-col items-center justify-center gap-2 rounded-2xl border bg-muted text-muted-foreground"
	>
		<ImageOff class="size-12" aria-hidden="true" />
		<p class="text-sm">Belum ada foto</p>
	</div>
{/if}
