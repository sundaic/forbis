import type { Action } from './animate.js';
import type { Who } from './outfits.js';

/** The still pictures. `at` is the moment of the animation that is photographed. */
export const poses = [
	{ name: 'santri-wave', who: 'santri', action: 'wave', at: 0.18 },
	{ name: 'santri-think', who: 'santri', action: 'think', at: 0.4 },
	{ name: 'santri-point', who: 'santri', action: 'point', at: 0.2 },
	{ name: 'santri-cheer', who: 'santri', action: 'cheer', at: 0.37 },
	{ name: 'santriwati-wave', who: 'santriwati', action: 'wave', at: 0.18 },
	{ name: 'santriwati-point', who: 'santriwati', action: 'point', at: 0.2 },
	{ name: 'santriwati-cheer', who: 'santriwati', action: 'cheer', at: 0.37 },
	{ name: 'santriwati-think', who: 'santriwati', action: 'think', at: 0.4 },
	{ name: 'kurir-carry', who: 'kurir', action: 'carry', at: 0.3 },
	{ name: 'ustadz-point', who: 'ustadz', action: 'point', at: 0.2 },
	{ name: 'ustadz-wave', who: 'ustadz', action: 'wave', at: 0.18 },
	{ name: 'ibu-wave', who: 'ibu', action: 'wave', at: 0.18 },
	{ name: 'koki-wave', who: 'koki', action: 'wave', at: 0.18 },
	{ name: 'penjahit-wave', who: 'penjahit', action: 'wave', at: 0.18 },
	{ name: 'guru-read', who: 'guru', action: 'read', at: 0.3 },
	{ name: 'desainer-point', who: 'desainer', action: 'point', at: 0.2 },
	{ name: 'pengrajin-cheer', who: 'pengrajin', action: 'cheer', at: 0.37 },
	{ name: 'nenek-wave', who: 'nenek', action: 'wave', at: 0.18 },
	{ name: 'anak-dance', who: 'anak', action: 'dance', at: 0.4 },
	{ name: 'annisa-cheer', who: 'annisa', action: 'cheer', at: 0.37 }
] satisfies { name: string; who: Who; action: Action; at: number }[];

export type Pose = (typeof poses)[number]['name'];
