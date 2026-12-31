<script lang="ts">
	import { enhance } from '$app/forms';
	import {
		LifeBuoy,
		LogOut,
		MonitorSmartphone,
		ReceiptText,
		ShieldCheck,
		ShoppingCart,
		Store
	} from '@lucide/svelte';
	import AccountShell from '#lib/components/account/AccountShell.svelte';
	import EmailForm from '#lib/components/account/EmailForm.svelte';
	import PrivacyPanel from '#lib/components/account/PrivacyPanel.svelte';
	import ProfileForm from '#lib/components/account/ProfileForm.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const me = $derived(data.me);
	const isAdmin = $derived(me.role !== 'user');
	const role = $derived(isAdmin ? 'Admin' : me.business ? 'Mitra penjual' : 'Pembeli');
	const links = $derived([
		{ href: '/pesanan', label: 'Pesanan', icon: ReceiptText },
		{ href: '/keranjang', label: 'Keranjang', icon: ShoppingCart },
		isAdmin
			? { href: '/admin', label: 'Panel admin', icon: ShieldCheck }
			: me.business
				? { href: '/toko', label: 'Toko saya', icon: Store }
				: { href: '/toko/daftar', label: 'Buka toko', icon: Store },
		{ href: '/tiket', label: 'Tiket', icon: LifeBuoy },
		{ href: '/akun/perangkat', label: 'Perangkat', icon: MonitorSmartphone }
	]);
	const DOCUMENTS = {
		terms: { label: 'Syarat dan Ketentuan', href: '/syarat' },
		privacy: { label: 'Kebijakan Privasi', href: '/privasi' }
	};
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<AccountShell>
	<PageHeader title="Akun saya" noindex />
	<div class="flex flex-col gap-2 sm:gap-4">
		<div
			class="panel-brand pattern-stars rise flex flex-wrap items-center gap-3 rounded-2xl p-3 sm:gap-5 sm:rounded-3xl sm:p-7"
		>
			<span
				class="flex size-12 shrink-0 items-center justify-center rounded-full bg-gold text-lg font-extrabold text-foreground ring-4 ring-white/20 sm:size-20 sm:text-3xl"
				aria-hidden="true"
			>
				{me.name.charAt(0).toUpperCase()}
			</span>
			<div class="min-w-0 flex-1">
				<p class="truncate font-extrabold sm:text-2xl">{me.name}</p>
				<p class="truncate text-xs sm:text-sm">{me.email}</p>
				<p
					class="mt-1 hidden rounded-full bg-white/15 px-2.5 py-0.5 text-xs font-semibold sm:inline-block"
				>
					{role}
				</p>
			</div>
			<Mascot pose="santri-wave" class="pop-in hidden size-32 2xl:block" />
			<form method="POST" action="/keluar">
				<Button type="submit" variant="secondary" class="min-h-11">
					<LogOut aria-hidden="true" /> Keluar
				</Button>
			</form>
		</div>

		<ul class="grid grid-cols-5 gap-1 sm:grid-cols-3 sm:gap-3 xl:grid-cols-5">
			{#each links as link (link.href)}
				<li>
					<a
						href={link.href}
						class="lift flex h-full min-h-16 flex-col items-center justify-center gap-1 rounded-2xl border bg-card p-1 text-center text-[0.65rem] leading-tight font-semibold shadow-sm hover:border-primary sm:min-h-24 sm:gap-2 sm:p-3 sm:text-sm"
					>
						<span class="rounded-full bg-primary/10 p-1.5 text-primary sm:p-3" aria-hidden="true">
							<link.icon class="size-4 sm:size-6" />
						</span>
						{link.label}
					</a>
				</li>
			{/each}
		</ul>

		<FormMessage
			message={form?.which === 'consent' ? (form.success ?? form.message) : null}
			success={Boolean(form?.success)}
		/>
		{#each me.pending_consents as consent (consent.document)}
			<form
				method="POST"
				action="?/consent"
				{@attach enhance(busy)}
				class="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-warning p-4 text-warning-foreground"
			>
				<p class="text-sm font-medium">
					<a href={DOCUMENTS[consent.document].href} class="font-bold underline">
						{DOCUMENTS[consent.document].label}
					</a>
					versi {consent.version} belum kamu setujui.
				</p>
				<input type="hidden" name="document" value={consent.document} />
				<input type="hidden" name="version" value={consent.version} />
				<Button type="submit" class="min-h-11">Saya setuju</Button>
			</form>
		{/each}

		<ProfileForm {me} {form} />
		<EmailForm email={me.email} {form} />
		<PrivacyPanel {form} />
	</div>
</AccountShell>
