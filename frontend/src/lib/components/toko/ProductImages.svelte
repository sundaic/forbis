<script lang="ts">
	import { ChevronLeft, ChevronRight, Upload } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import type { ImageOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import Confirm from './Confirm.svelte';

	const MAX = 5;

	let { images, error }: { images: ImageOut[]; error?: string } = $props();
</script>

<section
	class="rounded-2xl border bg-card p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6"
	aria-labelledby="photos"
>
	<h2 id="photos" class="text-lg font-bold">Foto ({images.length}/{MAX})</h2>
	<p class="mb-3 text-sm text-muted-foreground">Foto pertama jadi sampul di katalog.</p>

	{#if images.length}
		<ul class="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
			{#each images as image, i (image.id)}
				<li class="flex flex-col gap-2 [&_summary]:w-full [&_summary]:justify-center">
					<div class="relative aspect-square overflow-hidden rounded-xl border bg-muted">
						<img src={image.url} alt={`Foto ${i + 1}`} class="size-full object-cover" />
						{#if i === 0}
							<span class="absolute top-2 left-2 rounded-full bg-card px-2 text-xs font-bold">
								Sampul
							</span>
						{/if}
					</div>
					<form
						method="POST"
						action="?/move"
						{@attach enhance(busy)}
						class="flex justify-center gap-2"
					>
						<input type="hidden" name="image_id" value={image.id} />
						<Button
							type="submit"
							name="to"
							value="left"
							variant="outline"
							disabled={i === 0}
							aria-label={`Geser foto ${i + 1} ke depan`}
						>
							<ChevronLeft class="size-4" aria-hidden="true" />
						</Button>
						<Button
							type="submit"
							name="to"
							value="right"
							variant="outline"
							disabled={i === images.length - 1}
							aria-label={`Geser foto ${i + 1} ke belakang`}
						>
							<ChevronRight class="size-4" aria-hidden="true" />
						</Button>
					</form>
					<Confirm label="Hapus" warning={`Hapus foto ${i + 1}?`}>
						<form method="POST" action="?/removePhoto" {@attach enhance(busy)}>
							<input type="hidden" name="image_id" value={image.id} />
							<Button type="submit" variant="destructive">Ya, hapus</Button>
						</form>
					</Confirm>
				</li>
			{/each}
		</ul>
	{/if}

	{#if images.length < MAX}
		<form
			method="POST"
			action="?/photo"
			enctype="multipart/form-data"
			{@attach enhance(busy)}
			class="flex flex-col items-start gap-3"
		>
			<div class="w-full min-w-0">
				<Field
					name="photo"
					label="Tambah foto"
					{error}
					type="file"
					accept="image/jpeg,image/png,image/webp"
					hint="JPG, PNG, atau WebP, maksimal 5 MB."
					required
				/>
			</div>
			<Button type="submit" variant="outline">
				<Upload class="size-4" aria-hidden="true" />Unggah
			</Button>
		</form>
	{/if}
</section>
