<script lang="ts">
	import { CircleAlert, CircleCheck, WifiOff, X } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import { beforeNavigate } from '$app/navigation';
	import { dismiss, dismissErrors, toast, toasts } from '#lib/toast.svelte.js';

	let offline = $state(false);

	beforeNavigate(dismissErrors);

	onMount(() => {
		offline = !navigator.onLine;
		const lost = () => (offline = true);
		const back = () => {
			offline = false;
			toast('Tersambung lagi.', true);
		};
		window.addEventListener('offline', lost);
		window.addEventListener('online', back);
		return () => {
			window.removeEventListener('offline', lost);
			window.removeEventListener('online', back);
		};
	});
</script>

<!-- Above the phone's bottom bar; bottom right on larger screens. The region exists up front so
     screen readers announce what appears in it. -->
<div
	class="pointer-events-none fixed inset-x-3 bottom-[calc(4rem+env(safe-area-inset-bottom))] z-50 flex flex-col gap-2 sm:inset-x-auto sm:right-4 sm:bottom-4 sm:w-96"
	aria-live="polite"
>
	{#if offline}
		<p
			class="flex items-center gap-2 rounded-xl bg-foreground px-3 py-2 text-sm font-medium text-background shadow-lg"
		>
			<WifiOff class="size-4 shrink-0" aria-hidden="true" />
			Kamu sedang offline.
		</p>
	{/if}
	{#each toasts as item (item.id)}
		<div
			role={item.success ? 'status' : 'alert'}
			class={[
				'pointer-events-auto flex animate-in items-start gap-2 rounded-xl border bg-card py-2 pr-1 pl-3 text-sm font-medium shadow-lg fade-in slide-in-from-bottom-4',
				item.success ? 'border-primary/40 text-primary' : 'border-destructive/40 text-destructive'
			]}
		>
			{#if item.success}
				<CircleCheck class="mt-1.5 size-4 shrink-0" aria-hidden="true" />
			{:else}
				<CircleAlert class="mt-1.5 size-4 shrink-0" aria-hidden="true" />
			{/if}
			<p class="flex-1 py-1 text-foreground">{item.message}</p>
			<button
				type="button"
				class="flex size-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted"
				aria-label="Tutup pesan"
				onclick={() => dismiss(item.id)}
			>
				<X class="size-4" aria-hidden="true" />
			</button>
		</div>
	{/each}
</div>
