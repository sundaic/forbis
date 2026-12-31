import {
	CircleCheckBig,
	CircleX,
	Hourglass,
	MessageSquareWarning,
	Package,
	Tag,
	Truck,
	Undo2,
	Wallet
} from '@lucide/svelte';
import type { Component } from 'svelte';
import type { Tone } from '#lib/labels.js';
import type { Action } from '#lib/mascot/animate.js';
import type { Who } from '#lib/mascot/outfits.js';
import type { Pose } from '#lib/mascot/poses.js';

/** Accent colour of cards, by status tone. */
export const TONE_STRIP: Record<Tone, string> = {
	neutral: 'bg-input',
	info: 'bg-primary',
	warning: 'bg-gold',
	success: 'bg-primary',
	danger: 'bg-destructive'
};

export const TONE_TILE: Record<Tone, string> = {
	neutral: 'bg-muted text-muted-foreground',
	info: 'bg-primary/10 text-primary',
	warning: 'bg-warning text-warning-foreground',
	success: 'bg-primary text-primary-foreground',
	danger: 'bg-destructive/10 text-destructive'
};

type Look = {
	icon: Component<{ class?: string }>;
	who: Who;
	action: Action;
	pose: Pose;
	speech: string;
};

const LOOKS: Record<string, Look> = {
	diajukan: {
		icon: Hourglass,
		who: 'santri',
		action: 'think',
		pose: 'santri-think',
		speech: 'Pesananmu sudah sampai ke penjual. Tunggu penawaran harganya, ya.'
	},
	ditawarkan: {
		icon: Tag,
		who: 'santriwati',
		action: 'point',
		pose: 'santriwati-point',
		speech: 'Penawaran harga sudah masuk. Cek dulu, lalu setujui kalau cocok.'
	},
	menunggu_bayar: {
		icon: Wallet,
		who: 'santri',
		action: 'point',
		pose: 'santri-point',
		speech: 'Tinggal satu langkah: bayar lewat QRIS, ya.'
	},
	dibayar: {
		icon: Package,
		who: 'santriwati',
		action: 'cheer',
		pose: 'santriwati-cheer',
		speech: 'Alhamdulillah, pembayaran diterima. Penjual akan memproses pesananmu.'
	},
	dikirim: {
		icon: Truck,
		who: 'kurir',
		action: 'walk',
		pose: 'kurir-carry',
		speech: 'Pesananmu sedang di jalan. Konfirmasi kalau sudah diterima.'
	},
	selesai: {
		icon: CircleCheckBig,
		who: 'santri',
		action: 'cheer',
		pose: 'santri-cheer',
		speech: 'Alhamdulillah, pesanan selesai. Jazakumullah sudah dukung usaha alumni.'
	},
	komplain: {
		icon: MessageSquareWarning,
		who: 'ustadz',
		action: 'point',
		pose: 'ustadz-point',
		speech: 'Komplainmu tercatat. Dana tetap ditahan dan admin ikut menengahi.'
	},
	direfund: {
		icon: Undo2,
		who: 'santriwati',
		action: 'think',
		pose: 'santriwati-think',
		speech: 'Pesanan ini direfund. Cek rincian pengembalian dananya, ya.'
	},
	batal: {
		icon: CircleX,
		who: 'santri',
		action: 'think',
		pose: 'santri-think',
		speech: 'Pesanan ini sudah dibatalkan.'
	}
};

const UNKNOWN: Look = {
	icon: Package,
	who: 'santri',
	action: 'wave',
	pose: 'santri-wave',
	speech: 'Cek perkembangan pesananmu di halaman ini.'
};

/** "dikirim" means something else when nothing is actually on the road. */
const SHIPPED: Record<string, string> = {
	ambil: 'Pesananmu siap diambil. Konfirmasi kalau sudah diterima.',
	jasa: 'Penjual menandai layananmu sudah diserahkan. Konfirmasi kalau sudah sesuai.'
};

export function orderLook(status: string, delivery?: string): Look {
	const look = LOOKS[status] ?? UNKNOWN;
	const speech = status === 'dikirim' && delivery ? SHIPPED[delivery] : undefined;
	return speech ? { ...look, speech } : look;
}
