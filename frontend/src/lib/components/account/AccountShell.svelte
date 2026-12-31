<script lang="ts">
	import { LifeBuoy, MonitorSmartphone, ReceiptText, UserRound } from '@lucide/svelte';
	import type { Snippet } from 'svelte';
	import DashboardShell from '#lib/components/DashboardShell.svelte';

	let { children }: { children: Snippet } = $props();

	const items = [
		{ href: '/akun', label: 'Profil', icon: UserRound },
		{ href: '/akun/perangkat', label: 'Perangkat', icon: MonitorSmartphone },
		{ href: '/pesanan', label: 'Pesanan', icon: ReceiptText },
		{ href: '/tiket', label: 'Tiket bantuan', icon: LifeBuoy }
	];
</script>

<DashboardShell label="Akun saya" {items}>{@render children()}</DashboardShell>
