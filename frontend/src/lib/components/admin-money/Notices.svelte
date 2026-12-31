<!-- Result of the last action: the confirm step, a success note or the server's errors. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import { ShieldAlert } from '@lucide/svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';
	import type { Review } from '#lib/server/admin-money.js';
	import Facts from '#lib/components/admin/Facts.svelte';

	let { form }: { form?: (FormState & { review?: Review; success?: string }) | null } = $props();

	const problem = $derived(
		form?.message
			? [...new Set([form.message, ...Object.values(form.errors ?? {})])].join(' — ')
			: null
	);
	const reveal = (node: HTMLElement) => {
		node.scrollIntoView({ block: 'center' });
		node.focus({ preventScroll: true });
	};
</script>

<div class="mb-4 flex flex-col gap-3 empty:hidden">
	<FormMessage message={problem} />
	{#if form?.code === 'RECONCILIATION_REQUIRED'}
		<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- admin route -->
		<a href="/admin/rekonsiliasi" class="font-semibold text-primary underline">
			Buka rekonsiliasi
		</a>
	{/if}
	<FormMessage message={form?.success} success />
	{#if form?.review}
		{const review = $derived(form.review)}
		<section
			{@attach reveal}
			tabindex="-1"
			aria-labelledby="review-title"
			class="rounded-2xl border-2 border-gold bg-warning/40 p-4 shadow-md sm:p-6"
		>
			<h2 id="review-title" class="flex items-center gap-2 text-lg font-bold">
				<ShieldAlert class="size-5 shrink-0" aria-hidden="true" />
				{review.title}?
			</h2>
			<p class="mt-1 text-sm">Periksa lagi. Langkah ini tidak bisa dibatalkan.</p>
			<div class="my-4"><Facts items={review.rows} /></div>
			<form method="post" action="?/{review.action}" {@attach enhance(busy)}>
				{#each Object.entries(review.hidden) as [name, value] (name)}
					<input type="hidden" {name} {value} />
				{/each}
				<input type="hidden" name="confirm" value="1" />
				<div class="flex flex-wrap gap-2">
					<Button type="submit" class="min-h-11 px-5">Ya, lanjutkan</Button>
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- reload this page -->
					<a href="?" class="inline-flex min-h-11 items-center rounded-lg border bg-card px-5">
						Batal
					</a>
				</div>
			</form>
		</section>
	{/if}
</div>
