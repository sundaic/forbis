<script lang="ts">
	import type { LayoutProps } from './$types';
	import {
		FileSignature,
		LayoutDashboard,
		Package,
		Settings,
		ShoppingBag,
		Wallet
	} from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import DashboardShell from '#lib/components/DashboardShell.svelte';

	let { data, children }: LayoutProps = $props();

	const items = [
		{ section: '', href: '/toko', label: 'Ringkasan', icon: LayoutDashboard },
		{ section: 'produk', href: '/toko/produk', label: 'Produk', icon: Package },
		{ section: 'pesanan', href: '/toko/pesanan', label: 'Pesanan masuk', icon: ShoppingBag },
		{ section: 'saldo', href: '/toko/saldo', label: 'Saldo', icon: Wallet },
		{ section: 'perjanjian', href: '/toko/perjanjian', label: 'Perjanjian', icon: FileSignature },
		{ section: 'pengaturan', href: '/toko/pengaturan', label: 'Pengaturan', icon: Settings }
	];
	const visible = $derived(items.filter((item) => data.sections.includes(item.section)));
</script>

{#snippet content()}
	{#if data.status === 'ditangguhkan'}
		<div class="mb-4 rounded-2xl border border-destructive/30 bg-destructive/10 p-4 text-sm">
			<p class="font-bold text-destructive">Usaha kamu sedang ditangguhkan</p>
			{#if data.reason}<p class="break-words">Alasan: {data.reason}</p>{/if}
			<p class="mt-1">
				Kamu tidak bisa mengubah produk, memberi penawaran, atau mengubah pengaturan. Pesanan dan
				saldo tetap bisa dilihat.
			</p>
			<a
				href={resolve('/tiket/baru')}
				class="inline-flex min-h-11 items-center font-semibold text-primary underline"
			>
				Ajukan keberatan ke Forbis
			</a>
		</div>
	{/if}
	{@render children()}
{/snippet}

<!-- Applicants get a focused flow without the dashboard menu. -->
{#if data.sections.includes('')}
	<DashboardShell label="Toko saya" items={visible}>{@render content()}</DashboardShell>
{:else}
	<div class="mx-auto max-w-2xl">{@render content()}</div>
{/if}
