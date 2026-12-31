<script lang="ts">
	import type { PageProps } from './$types';
	import { Check, Clock, ShieldAlert } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import AlumniStep from '#lib/components/toko/AlumniStep.svelte';
	import BankFields from '#lib/components/toko/BankFields.svelte';
	import Confirm from '#lib/components/toko/Confirm.svelte';
	import IdentityStep from '#lib/components/toko/IdentityStep.svelte';
	import ProfileFields from '#lib/components/toko/ProfileFields.svelte';
	import ReviewStep from '#lib/components/toko/ReviewStep.svelte';
	import { completed, STEPS } from '#lib/components/toko/wizard.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const application = $derived(data.application);
	const done = $derived(completed(application));
	const current = $derived(
		STEPS.find((s) => s.id === data.step) ?? STEPS.find((s) => !done[s.id]) ?? STEPS[4]
	);
	const index = $derived(STEPS.indexOf(current));
	const notes = $derived<Record<string, string>>(application?.review_notes ?? {});
	const errors = $derived<Record<string, string>>(form?.errors ?? {});
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

{#if data.isAdmin}
	<PageHeader title="Daftar usaha" noindex />
	<Empty
		title="Akun admin tidak bisa mendaftar"
		description="Pakai akun biasa untuk membuka toko."
		icon={ShieldAlert}
	/>
{:else if application?.status === 'menunggu_review'}
	<PageHeader title="Sedang direview" noindex />
	<Empty
		title="Pendaftaranmu sudah kami terima"
		description="Tim Forbis sedang memeriksa datamu. Targetnya dijawab dalam 3 hari kerja lewat email."
		icon={Clock}
	>
		{#if application.submitted_at}
			<p class="w-full text-sm text-muted-foreground">
				Dikirim {formatWib(application.submitted_at)}
			</p>
		{/if}
		<Button href="/katalog">Lihat-lihat katalog</Button>
	</Empty>
{:else}
	<PageHeader
		title="Daftarkan usahamu"
		description="Disimpan per langkah, bisa dilanjutkan kapan saja."
		noindex
	/>

	{#if data.saved && !form && index > 0}
		<div class="mb-4">
			<FormMessage success message={`Data ${STEPS[index - 1]?.title.toLowerCase()} tersimpan.`} />
		</div>
	{/if}

	{#if application?.status === 'ditolak'}
		<div class="mb-4 rounded-2xl border border-destructive/30 bg-destructive/10 p-4" role="status">
			<p class="font-bold text-destructive">Pendaftaran sebelumnya ditolak</p>
			<p class="text-sm">{notes.reason ?? 'Tidak ada alasan tertulis.'}</p>
			<p class="mt-1 text-sm">Perbaiki datamu lalu simpan untuk mengajukan lagi.</p>
		</div>
	{:else if application?.status === 'perlu_perbaikan'}
		<div class="mb-4 rounded-2xl border border-gold/50 bg-warning/40 p-4" role="status">
			<p class="font-bold">Ada data yang perlu diperbaiki</p>
			<p class="text-sm">Langkah bertanda ! punya catatan dari verifikator.</p>
		</div>
	{/if}

	<nav aria-label="Langkah pendaftaran" class="mb-4">
		<p class="mb-2 text-sm font-semibold">Langkah {index + 1} dari {STEPS.length}</p>
		<progress
			max={STEPS.length}
			value={index + 1}
			aria-label="Kemajuan pendaftaran"
			class="mb-2 h-2 w-full accent-primary"
		></progress>
		<ol class="grid grid-cols-5 gap-1">
			{#each STEPS as step, i (step.id)}
				<li class="min-w-0">
					<a
						href={`?langkah=${step.id}`}
						aria-current={step.id === current.id ? 'step' : undefined}
						class={[
							'flex min-h-11 flex-col items-center justify-center rounded-lg text-center text-xs',
							step.id === current.id ? 'bg-primary/10 font-bold text-primary' : 'hover:bg-muted'
						]}
					>
						{#if step.note && notes[step.note]}
							<span class="font-bold text-destructive">
								!<span class="sr-only"> perlu perbaikan</span>
							</span>
						{:else if done[step.id]}
							<Check class="size-4 text-primary" aria-label="Lengkap" />
						{:else}
							<span aria-hidden="true">{i + 1}</span>
						{/if}
						<span class="max-w-full truncate">{step.title}</span>
					</a>
				</li>
			{/each}
		</ol>
	</nav>

	{#if current.note && notes[current.note]}
		<p class="mb-4 rounded-xl border border-gold/50 bg-warning/40 p-3 text-sm" role="note">
			<strong>Catatan verifikator:</strong>
			{notes[current.note]}
		</p>
	{/if}

	{#key current.id}
		<form
			method="POST"
			action={`?langkah=${current.id}&/${current.action}`}
			enctype="multipart/form-data"
			{@attach enhance(busy)}
			class="flex flex-col gap-4 rounded-2xl border bg-card p-4 sm:p-6"
		>
			<h2 class="text-lg font-bold">{current.title}</h2>
			<FormMessage message={form?.message} />
			{#if current.id === 'identitas'}
				<IdentityStep saved={application?.identity} {form} />
			{:else if current.id === 'alumni'}
				<AlumniStep saved={application?.alumni} {form} />
			{:else if current.id === 'usaha'}
				<ProfileFields
					values={{ ...application?.business, ...form?.values }}
					{errors}
					categories={data.categories}
				/>
			{:else if current.id === 'rekening'}
				<BankFields values={{ ...application?.bank, ...form?.values }} {errors} />
			{:else if application}
				<ReviewStep {application} categories={data.categories} versions={data.versions} {form} />
			{:else}
				<p class="text-sm">Isi langkah sebelumnya dulu, baru bisa dikirim.</p>
			{/if}
			<div class="flex flex-wrap items-center justify-between gap-2">
				{#if index > 0}
					<Button variant="ghost" href={`?langkah=${STEPS[index - 1]?.id}`}>Kembali</Button>
				{:else}
					<span></span>
				{/if}
				<div class="flex flex-wrap gap-2">
					{#if current.id !== 'kirim' && done[current.id]}
						<Button variant="outline" href={`?langkah=${STEPS[index + 1]?.id}`}>Lewati</Button>
					{/if}
					{#if current.id !== 'kirim' || application}
						<Button type="submit" size="lg">
							{current.id === 'kirim' ? 'Kirim untuk direview' : 'Simpan & lanjut'}
						</Button>
					{/if}
				</div>
			</div>
		</form>
	{/key}

	{#if data.deleted && !application}
		<FormMessage success message="Draf pendaftaran dan berkasnya sudah dihapus." />
	{/if}

	{#if application?.status === 'draf' || application?.status === 'ditolak'}
		<div class="mt-6 border-t pt-3">
			<Confirm
				label="Hapus pendaftaran"
				warning="Semua isian dan berkas yang diunggah dihapus. Tidak bisa dibatalkan."
			>
				<form method="POST" action="?/delete" {@attach enhance(busy)}>
					<Button type="submit" variant="destructive">Ya, hapus pendaftaran</Button>
				</form>
			</Confirm>
		</div>
	{/if}
{/if}
