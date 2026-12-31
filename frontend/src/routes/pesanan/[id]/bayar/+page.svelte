<script lang="ts">
	import { CircleCheck, Download, Loader, QrCode, ShieldAlert } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import { enhance } from '$app/forms';
	import { invalidate } from '$app/navigation';
	import AkadCard from '#lib/components/buyer/AkadCard.svelte';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import CopyButton from '#lib/components/buyer/CopyButton.svelte';
	import Countdown from '#lib/components/buyer/Countdown.svelte';
	import ProofForm from '#lib/components/buyer/ProofForm.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah } from '#lib/format.js';
	import { busy } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const POLL_MS = 5000;
	const payment = $derived(data.payment);
	const total = $derived(payment?.total_amount ?? data.order.total);
	const waiting = $derived(data.state === 'qr' || data.state === 'creating');
	const failure = $derived(form && 'message' in form ? form : undefined);
	// After "Saya sudah bayar" (or a failed upload) the proof form opens up.
	const showProof = $derived(
		Boolean(
			form &&
			('checked' in form ||
				'proofError' in form ||
				('code' in form && form.code === 'PROVIDER_ERROR') ||
				failure?.values?.note !== undefined)
		)
	);

	const refresh = () => void invalidate('app:payment');

	onMount(() => {
		const timer = setInterval(() => {
			if (waiting && document.visibilityState === 'visible') refresh();
		}, POLL_MS);
		return () => clearInterval(timer);
	});
</script>

<BackLink href="/pesanan/{data.order.id}" label="Kembali ke pesanan" />
<PageHeader title="Bayar pesanan #{data.order.id}" noindex>
	{#snippet actions()}
		{#if data.sandbox}
			<span class="rounded-full bg-warning px-3 py-1 text-xs font-bold text-warning-foreground">
				SANDBOX
			</span>
		{/if}
	{/snippet}
</PageHeader>

<div class="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
	<section
		class="space-y-4 rounded-2xl border bg-card p-4 text-center shadow-sm sm:rounded-3xl sm:p-6"
	>
		<div class="rounded-2xl bg-primary/10 p-3">
			<p class="text-sm text-muted-foreground">Total bayar</p>
			<p class="text-3xl font-extrabold text-primary tabular-nums sm:text-4xl">
				{formatRupiah(total)}
			</p>
		</div>

		<div class="text-left">
			<FormMessage message={failure?.message} />
			<FormMessage
				message={form && 'proofSent' in form
					? 'Bukti terkirim. Admin akan memeriksanya.'
					: undefined}
				success
			/>
		</div>

		{#if data.state === 'received'}
			<CircleCheck class="mx-auto size-12 text-primary" aria-hidden="true" />
			<p class="font-bold">Dana sudah kami terima</p>
			<p class="text-sm text-muted-foreground">
				Nominalnya tidak cocok untuk pesanan ini. Buka pesanan untuk mengisi rekening pengembalian
				dana atau hubungi bantuan.
			</p>
			<Button class="h-11 w-full" href="/pesanan/{data.order.id}">Buka pesanan</Button>
		{:else if !data.enabled}
			<div role="status" class="rounded-xl bg-warning p-4 text-warning-foreground">
				<ShieldAlert class="mx-auto mb-2 size-8" aria-hidden="true" />
				<p class="font-bold">Pembayaran sedang dijeda</p>
				<p class="text-sm">
					Jangan transfer dulu. Coba lagi nanti, pesananmu tetap tersimpan sampai batas waktunya.
				</p>
			</div>
		{:else if data.state === 'qr' && payment?.qr_url}
			<p class="rounded-lg bg-warning p-2 text-sm font-bold text-warning-foreground">
				Bayar persis sesuai nominal
			</p>
			<div class="flex justify-center">
				<CopyButton value={String(total)} label="Salin nominal" />
			</div>
			<img
				src={payment.qr_url}
				alt="Kode QRIS untuk membayar {formatRupiah(total)}"
				width="280"
				height="280"
				class="mx-auto aspect-square w-full max-w-70 rounded-xl border bg-card object-contain p-2"
			/>
			<Button
				variant="ghost"
				class="h-11"
				href={payment.qr_url}
				target="_blank"
				rel="noopener noreferrer"
			>
				<Download aria-hidden="true" /> Buka / simpan gambar QR
			</Button>
			<Countdown until={payment.expired_at} onexpire={refresh} />
			<p class="text-sm text-muted-foreground">
				Pindai dengan aplikasi bank atau e-wallet apa saja. Halaman ini memperbarui sendiri.
			</p>
		{:else if data.state === 'creating'}
			<Loader class="mx-auto size-10 animate-spin text-primary" aria-hidden="true" />
			<p class="font-semibold">Kode QR sedang dibuat…</p>
			<Button variant="outline" class="h-11 w-full" href="/pesanan/{data.order.id}/bayar">
				Muat ulang
			</Button>
		{:else}
			<QrCode class="mx-auto size-16 text-primary/60" aria-hidden="true" />
			{#if data.state === 'expired'}
				<p class="font-bold">Kode QR sudah kedaluwarsa</p>
				<p class="text-sm text-muted-foreground">
					Buat yang baru. Kalau sudah terlanjur membayar, tekan "Saya sudah bayar".
				</p>
			{:else}
				<p class="text-sm text-muted-foreground">
					Bayar dengan QRIS dari aplikasi bank atau e-wallet apa saja.
				</p>
			{/if}
			<form method="POST" action="?/create" {@attach enhance(busy)}>
				<Button type="submit" class="h-12 w-full text-base font-bold">
					{data.state === 'expired' ? 'Buat QR baru' : 'Tampilkan kode QR'}
				</Button>
			</form>
		{/if}

		{#if payment?.transaction_id && data.state !== 'received'}
			<form method="POST" action="?/check" {@attach enhance(busy)}>
				<Button type="submit" variant="outline" class="h-11 w-full">Saya sudah bayar</Button>
			</form>
			{#if form && 'checked' in form}
				<p role="status" class="text-sm">
					Pembayaran belum terdeteksi. Tunggu sebentar, atau kirim buktinya di bawah.
				</p>
			{/if}
			{#if showProof}
				<ProofForm
					error={form && 'proofError' in form ? failure?.message : undefined}
					note={failure?.values?.note}
				/>
			{/if}
		{/if}
	</section>

	<AkadCard order={data.order} {payment} />
</div>
