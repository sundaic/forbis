/** Who is who: clothes, headwear, build, and what they carry. */
import { GOLD, GREEN, INK, WHITE } from './kit.js';

export type Outfit = {
	top: number;
	legs: 'sarong' | 'gamis' | 'trousers';
	bottom: number;
	sarong?: [base: string, stripe: string];
	cover: 'peci' | 'hijab' | 'helmet' | 'chef' | 'caping' | 'cap';
	coverColor: number;
	apron?: number;
	beard?: boolean;
	moustache?: boolean;
	glasses?: boolean;
	parcel?: boolean;
	holds?: 'book' | 'basket' | 'spoon' | 'stick' | 'laptop' | 'balloons';
	/** Measuring tape around the neck, or a school bag on the back. */
	wears?: 'tape' | 'backpack' | 'headset';
	/** Width and height of the body. */
	build?: [width: number, height: number];
};

const PECI = 0x23262d;

export const OUTFITS = {
	santri: {
		top: WHITE,
		legs: 'sarong',
		bottom: GREEN,
		sarong: ['#0f6b4f', '#0a4433'],
		cover: 'peci',
		coverColor: PECI
	},
	santriwati: {
		top: 0x1f8a68,
		legs: 'gamis',
		bottom: 0x1f8a68,
		cover: 'hijab',
		coverColor: GOLD,
		apron: WHITE
	},
	kurir: {
		top: GOLD,
		legs: 'trousers',
		bottom: 0x30424f,
		cover: 'helmet',
		coverColor: GREEN,
		parcel: true
	},
	ustadz: {
		top: WHITE,
		legs: 'sarong',
		bottom: 0x6d4b33,
		sarong: ['#7a5236', '#4d3120'],
		cover: 'peci',
		coverColor: WHITE,
		beard: true,
		glasses: true
	},
	warga: { top: 0x3d7fb8, legs: 'trousers', bottom: 0x3b4650, cover: 'peci', coverColor: PECI },
	ibu: {
		top: 0xc8655a,
		legs: 'gamis',
		bottom: 0xc8655a,
		cover: 'hijab',
		coverColor: 0x7a4b78,
		holds: 'basket'
	},
	koki: {
		top: WHITE,
		legs: 'trousers',
		bottom: INK,
		cover: 'chef',
		coverColor: WHITE,
		apron: 0xd8574a,
		moustache: true,
		holds: 'spoon',
		build: [1.18, 0.98]
	},
	penjahit: {
		top: 0x8a5aa8,
		legs: 'gamis',
		bottom: 0x8a5aa8,
		cover: 'hijab',
		coverColor: 0xf2a0b4,
		wears: 'tape'
	},
	guru: {
		top: 0x2c6e8f,
		legs: 'trousers',
		bottom: 0x2b3038,
		cover: 'peci',
		coverColor: PECI,
		glasses: true,
		holds: 'book',
		build: [0.94, 1.06]
	},
	desainer: {
		top: 0x30424f,
		legs: 'trousers',
		bottom: 0x8a6a48,
		cover: 'cap',
		coverColor: 0xd8574a,
		wears: 'headset',
		holds: 'laptop'
	},
	pengrajin: {
		top: 0x6aa84f,
		legs: 'trousers',
		bottom: 0x4a372b,
		cover: 'caping',
		coverColor: 0xe0b56a,
		moustache: true,
		build: [1.06, 1]
	},
	nenek: {
		top: 0x3f8f8a,
		legs: 'gamis',
		bottom: 0x3f8f8a,
		cover: 'hijab',
		coverColor: WHITE,
		glasses: true,
		holds: 'stick',
		build: [1.05, 0.9]
	},
	anak: {
		top: 0xd8574a,
		legs: 'trousers',
		bottom: 0x3d7fb8,
		cover: 'peci',
		coverColor: WHITE,
		wears: 'backpack'
	},
	annisa: {
		top: 0xf2a0b4,
		legs: 'gamis',
		bottom: 0xf2a0b4,
		cover: 'hijab',
		coverColor: 0x5cc0b0,
		holds: 'balloons'
	}
} satisfies Record<string, Outfit>;

export type Who = keyof typeof OUTFITS;
