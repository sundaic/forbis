<script lang="ts">
	import { enhance } from '$app/forms';
	import { LogOut, Monitor, Smartphone } from '@lucide/svelte';
	import AccountShell from '#lib/components/account/AccountShell.svelte';
	import { deviceLabel } from '#lib/components/account/device.js';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();
</script>

<AccountShell>
	<PageHeader
		title="Perangkat"
		description="Tempat akunmu sedang masuk."
		mascot="santri-point"
		noindex
	/>
	<div class="flex flex-col gap-3">
		<FormMessage message={form?.success ?? form?.message} success={Boolean(form?.success)} />
		{#if data.devices.length}
			<ul class="flex flex-col gap-3">
				{#each data.devices as device (device.id)}
					{const name = $derived(device.device_name ?? deviceLabel(device.user_agent))}
					{const Icon = $derived(/Android|iOS/.test(name) ? Smartphone : Monitor)}
					<li
						class={[
							'rise flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-3 shadow-sm sm:gap-4 sm:p-4',
							device.current && 'border-primary/50 bg-linear-to-r from-primary/10 to-card'
						]}
					>
						<span class="rounded-xl bg-primary/10 p-3 text-primary" aria-hidden="true">
							<Icon class="size-6" />
						</span>
						<div class="min-w-0 flex-1">
							<p class="font-bold">
								{name}
								{#if device.current}
									<span
										class="ml-1 rounded-full bg-primary px-2 py-0.5 text-xs text-primary-foreground"
									>
										Perangkat ini
									</span>
								{/if}
							</p>
							<p class="text-sm text-muted-foreground">
								Aktif terakhir {formatWib(device.last_seen_at)}
							</p>
							<p class="text-sm break-words text-muted-foreground">
								IP {device.ip} · masuk {formatWib(device.created_at)}
							</p>
						</div>
						{#if !device.current}
							<form method="POST" action="?/revoke" {@attach enhance(busy)}>
								<input type="hidden" name="id" value={device.id} />
								<Button
									type="submit"
									variant="outline"
									class="min-h-11"
									aria-label={`Keluarkan ${name}`}
								>
									Keluarkan
								</Button>
							</form>
						{/if}
					</li>
				{/each}
			</ul>
		{:else}
			<Empty title="Tidak ada perangkat" mascot="santri-think" description="Halaman ini kosong.">
				<Button href="/akun/perangkat" variant="outline">Ke halaman pertama</Button>
			</Empty>
		{/if}
		<Pagination meta={data.meta} />

		<details class="rounded-2xl border border-destructive/30 bg-card">
			<summary
				class="flex min-h-14 cursor-pointer list-none items-center gap-3 px-4 font-bold text-destructive"
			>
				<LogOut class="size-5" aria-hidden="true" /> Keluar dari semua perangkat
			</summary>
			<form
				method="POST"
				action="?/all"
				{@attach enhance(busy)}
				class="flex flex-col items-start gap-3 px-4 pb-4"
			>
				<p class="text-sm">Termasuk perangkat ini. Kamu harus masuk lagi dengan kode email.</p>
				<Button type="submit" variant="destructive" class="min-h-11">Ya, keluarkan semua</Button>
			</form>
		</details>
	</div>
</AccountShell>
