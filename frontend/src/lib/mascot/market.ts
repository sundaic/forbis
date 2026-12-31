/**
 * "Pasar Santri": one stall per catalog category, the cast around them. Tapping a stall opens that
 * category; the same links exist as HTML below the scene for keyboards and screen readers.
 */
import * as THREE from 'three';
import { animate, type Action } from './animate.js';
import { character, type Character } from './characters.js';
import {
	becak,
	bird,
	cart,
	cat,
	cloud,
	confetti,
	flutter,
	glow,
	lantern,
	sky,
	steam
} from './critters.js';
import { fit } from './frame.js';
import { GOLD, part, star } from './kit.js';
import type { Who } from './outfits.js';
import { AWNINGS, scenery, SPOTS, stall, type Category } from './scenery.js';
import { lights, mountStage } from './stage.js';

/** Who keeps which stall, and what they say. */
const KEEPERS: Record<string, { who: Who; busy: Action; lines: string[] }> = {
	makanan: {
		who: 'koki',
		busy: 'work',
		lines: ['Masih hangat, dimasak hari ini!', 'Cicip dulu dengan mata, ya.']
	},
	fashion: {
		who: 'penjahit',
		busy: 'work',
		lines: ['Mau ukuran berapa, kak?', 'Jahitannya rapi, insya Allah awet.']
	},
	jasa: {
		who: 'desainer',
		busy: 'read',
		lines: ['Butuh desain atau servis? Saya bantu.']
	},
	pendidikan: { who: 'guru', busy: 'read', lines: ['Ilmu itu cahaya. Mari belajar.'] },
	lainnya: {
		who: 'pengrajin',
		busy: 'work',
		lines: ['Buatan tangan, satu per satu.']
	}
};

type Member = {
	figure: Character;
	/** Where it is and what it does at `time`; `facing` is the heading in radians. */
	step: (time: number) => { action: Action; x?: number; facing?: number; pace?: number };
	lines: string[];
};

/** The rickshaw's track along the front edge. */
const LANE = 2.98;

/** A spoken line and where to show it, as fractions of the canvas. */
export type Said = { text: string; x: number; y: number };

/**
 * A stroll along x: ease from one end to the other, stop there facing the viewer for a moment,
 * then walk back.
 */
function stroll(time: number, range: number, speed: number) {
	const walk = (range * 2) / speed;
	const pause = 2.6;
	const moment = time % ((walk + pause) * 2);
	const back = moment >= walk + pause;
	const within = back ? moment - walk - pause : moment;
	const part = Math.min(within / walk, 1);
	const eased = part * part * (3 - 2 * part);
	const heading = back ? -1 : 1;
	return {
		x: heading * (eased * 2 - 1) * range,
		moving: within < walk,
		facing: within < walk ? (heading * Math.PI) / 2 : 0,
		heading
	};
}

export function mountMarket(
	canvas: HTMLCanvasElement,
	categories: Category[],
	{ onPick, onSay }: { onPick: (slug: string) => void; onSay: (said: Said) => void }
) {
	// Phones show the market small: fewer extras keep it smooth.
	const roomy = window.innerWidth >= 640;
	const hour = Number(
		new Intl.DateTimeFormat('en-GB', {
			hour: 'numeric',
			hourCycle: 'h23',
			timeZone: 'Asia/Jakarta'
		}).format(new Date())
	);
	const night = hour >= 18 || hour < 5;

	const scene = new THREE.Scene();
	lights(scene);
	scene.add(scenery());

	const shade = new THREE.MeshBasicMaterial({
		color: 0x3b2a18,
		transparent: true,
		opacity: 0.2,
		depthWrite: false
	});
	const disc = new THREE.CircleGeometry(0.55, 16);
	const unseen = new THREE.MeshBasicMaterial({ visible: false });
	const members: Member[] = [];
	const hits: THREE.Object3D[] = [];

	const join = (
		figure: Character,
		{
			at: [x, z],
			turn = 0,
			size = 0.66,
			counter = false,
			...member
		}: Omit<Member, 'figure'> & {
			at: [number, number];
			turn?: number;
			size?: number;
			/** Stands behind a stall: only the head answers, so the stall stays tappable. */
			counter?: boolean;
		}
	) => {
		figure.root.position.set(x, 0, z);
		figure.root.rotation.y = turn;
		figure.root.scale.setScalar(size);
		const spot = new THREE.Mesh(disc, shade);
		spot.rotation.x = -Math.PI / 2;
		spot.position.y = 0.012;
		const hit = new THREE.Mesh(
			counter ? new THREE.SphereGeometry(0.65) : new THREE.CylinderGeometry(0.6, 0.6, 2.3, 8),
			unseen
		);
		hit.position.y = counter ? 1.68 : 1.2;
		hit.userData.member = members.length;
		figure.root.add(spot, hit);
		hits.push(hit);
		scene.add(figure.root);
		members.push({ figure, ...member });
		return figure;
	};
	/** `action` for `seconds` out of every `every` seconds, otherwise `rest`. */
	const now =
		(action: Action, every: number, seconds: number, rest: Action = 'idle', shift = 0) =>
		(time: number) => ({ action: (time + shift) % every < seconds ? action : rest });

	const stalls = categories.slice(0, SPOTS.length).map((category, i) => {
		const [x, z] = SPOTS[i];
		const group = stall(category, AWNINGS[i]);
		group.position.set(x, 0, z);
		group.rotation.y = -x * 0.07;
		const hit = new THREE.Mesh(new THREE.BoxGeometry(1.8, 2, 1), unseen);
		hit.position.set(x, 1, z);
		hit.userData.slug = category.slug;
		scene.add(group, hit);

		const keeper = KEEPERS[category.slug] ?? KEEPERS.lainnya;
		join(character(keeper.who), {
			at: [x, z - 0.66],
			turn: -x * 0.07,
			counter: true,
			// Work, greet now and then, and work again.
			step: now('wave', 9 + i, 2.4, keeper.busy, i * 2.7),
			lines: keeper.lines
		});
		return { group, hit, slug: category.slug };
	});

	const walker = (
		figure: Character,
		{
			z,
			range,
			speed,
			offset,
			rest,
			size,
			lines
		}: {
			z: number;
			range: number;
			speed: number;
			offset: number;
			rest: Action;
			size?: number;
			lines: string[];
		}
	) =>
		join(figure, {
			at: [0, z],
			size,
			lines,
			step: (time) => {
				const { x, moving, facing } = stroll(time + offset, range, speed);
				return { x, facing, action: moving ? 'walk' : rest, pace: 0.55 + speed * 0.55 };
			}
		});

	join(character('santri'), {
		at: [-0.95, 2.05],
		step: (time) => {
			const beat = time % 14;
			const action: Action =
				beat < 3 ? 'wave' : beat > 5 && beat < 7.5 ? 'point' : beat > 10 ? 'look' : 'idle';
			return { action };
		},
		lines: ["Assalamu'alaikum! Ayo lihat lapaknya.", 'Ketuk lapaknya, nanti saya antar.']
	});
	join(character('ustadz'), {
		at: [0.75, 2],
		turn: -0.2,
		step: now('wave', 14, 2.5, 'idle', 5),
		lines: ['Akad yang jelas, insya Allah berkah.', '5% tiap penjualan jadi infaq.']
	});
	walker(character('ibu'), {
		z: 1.05,
		range: 1.6,
		speed: 0.55,
		offset: 2,
		rest: 'look',
		lines: ['Alhamdulillah, ketemu yang dicari.']
	});
	walker(character('kurir'), {
		z: -0.25,
		range: 1.7,
		speed: 0.95,
		offset: 7,
		rest: 'idle',
		lines: ['Paket siap diantar!', 'Permisi, numpang lewat.']
	});
	walker(character('anak'), {
		z: -1,
		range: 2.9,
		speed: 1.5,
		offset: 3,
		rest: 'dance',
		size: 0.46,
		lines: ['Aku mau jajan dulu!', 'Lihat, aku bisa joget!']
	});
	join(character('annisa'), {
		at: [-2.1, 2],
		turn: 0.35,
		size: 0.48,
		step: now('cheer', 8, 2.2, 'look'),
		lines: ['Balonku ada tiga!']
	});
	if (roomy) {
		join(character('nenek'), {
			at: [-4.7, -0.4],
			turn: 0.6,
			step: now('wave', 12, 2.4, 'look', 8),
			lines: ['Cucu nenek alumni pondok juga, lho.']
		});
		join(character('warga', { top: 0x2f8f6b, coverColor: 0xfdfaf0 }), {
			at: [-4.6, 1.05],
			turn: 0.6,
			step: now('clap', 10, 2.5, 'look', 4),
			lines: ['Ramai dan rapi, masya Allah.']
		});
		join(character('ibu', { top: 0x3d7fb8, bottom: 0x3d7fb8, coverColor: 0xf2b632 }), {
			at: [4.7, 0.15],
			turn: -0.5,
			step: now('wave', 11, 2.2, 'idle', 6),
			lines: ['Yang ini buat oleh-oleh.']
		});
	}

	// The food cart, parked, with its owner behind it.
	const gerobak = cart();
	gerobak.root.scale.setScalar(0.7);
	gerobak.root.position.set(4.3, 0, 1.85);
	gerobak.root.rotation.y = -0.35;
	scene.add(gerobak.root);
	join(character('warga', { top: 0xd8574a, apron: 0xfdfaf0 }), {
		at: [4.5, 1.35],
		turn: -0.35,
		counter: true,
		step: now('wave', 7, 2, 'work', 1),
		lines: ['Bakpao hangat, barakallah!']
	});

	// The rickshaw crosses the front; its rider pedals behind.
	const rickshaw = becak();
	rickshaw.root.scale.setScalar(0.68);
	rickshaw.root.position.z = LANE;
	scene.add(rickshaw.root);
	const rider = join(character('pengrajin', { top: 0xd8574a }), {
		at: [0, LANE],
		size: 0.56,
		step: () => ({ action: 'walk' }),
		lines: ['Becaknya kosong, mau diantar?']
	});

	const sitter = cat(0xf2a14b);
	sitter.root.position.set(1.75, 0, 2.1);
	sitter.root.rotation.y = -0.5;
	const napper = cat(0x6b6470);
	napper.root.position.set(-3.1, 0, 2);
	napper.root.rotation.y = 0.6;
	const flock = [0xfdfaf0, 0x8fd0f0, 0xfdfaf0].map((color) => bird(color));
	const starts = [-3.5, -1.6, 2.2];
	const clouds = starts.map((x, i) => {
		const puff = cloud();
		puff.scale.setScalar(0.75 + (i % 2) * 0.25);
		puff.position.set(x, 3.35 + (i % 2) * 0.25, -3.6);
		return puff;
	});
	const lamps = [-3, -1.5, 1.5, 3].map((x, i) => {
		const lamp = lantern(AWNINGS[(i + 1) % AWNINGS.length]);
		lamp.scale.setScalar(0.6);
		lamp.position.set(x, 2.15 + (x / 4.2) ** 2 * 0.5, -1.6);
		return lamp;
	});
	const heaven = sky(night);
	heaven.position.set(4.1, 3.45, -3.8);
	const party = confetti();
	const crest = part(scene, star(0.2, 0.07), GOLD, [0, 3.56, -2.42], { line: false });
	// Butterflies by day; fireflies and lamp halos after dark.
	const wings = flutter(night, roomy ? 9 : 5);
	const cooking = categories.findIndex((category) => category.slug === 'makanan');
	const [cookX, cookZ] = SPOTS[cooking] ?? SPOTS[0];
	const vapour = steam([
		[4.3, 0.85, 1.85],
		[cookX - 0.25, 1.05, cookZ]
	]);
	scene.add(sitter.root, napper.root, heaven, party.root, wings.root, vapour.root);
	if (night) scene.add(glow(lamps.map((lamp) => lamp.position)));
	scene.add(...flock.map((each) => each.root), ...clouds, ...lamps);

	const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);
	let view = fit(camera, 1.6);
	let lean = 0;
	let hovered: string | undefined;
	let clock = 0;
	let last = 0;
	/** The tapped member celebrates until then. */
	let happy = { member: -1, until: 0, dance: false };

	const update = (time: number) => {
		// Share of the way to the new pose this frame; the first frame lands on it.
		const ease = last ? 1 - Math.exp(-Math.max(time - last, 0) * 14) : 1;
		last = time;
		clock = time;
		members.forEach((member, i) => {
			const own = time + i * 1.3;
			const next = member.step(time);
			const tapped = happy.member === i && time < happy.until;
			const action = tapped ? (happy.dance ? 'dance' : 'cheer') : next.action;
			const { root } = member.figure;
			if (next.x !== undefined) root.position.x = next.x;
			const heading = tapped ? 0 : next.facing;
			if (heading !== undefined) root.rotation.y += (heading - root.rotation.y) * ease * 0.6;
			animate(member.figure, action, own * (next.pace ?? 1), ease);
		});

		const ride = stroll(time + 5, 2.5, 0.65);
		rickshaw.root.position.x = ride.x;
		rickshaw.root.rotation.y +=
			((ride.heading > 0 ? 0 : Math.PI) - rickshaw.root.rotation.y) * ease * 0.3;
		rickshaw.roll((-ride.x / 0.24) * 0.74);
		const ridden = Math.cos(rickshaw.root.rotation.y);
		rider.root.position.set(
			ride.x - ridden * 0.52,
			0.11,
			LANE + Math.sin(rickshaw.root.rotation.y) * 0.52
		);
		rider.root.rotation.y = rickshaw.root.rotation.y + Math.PI / 2;
		if (!ride.moving) for (const leg of rider.legs) leg.rotation.x = 0;

		sitter.update(time);
		napper.update(time + 2);
		flock.forEach((each, i) => {
			const angle = time * (0.42 + i * 0.05) + i * 2.1;
			each.root.position.set(
				Math.cos(angle) * (3.2 + i * 0.5),
				3.0 + Math.sin(time * 1.7 + i) * 0.18,
				Math.sin(angle) * 1.7 - 1
			);
			each.root.rotation.y = -angle;
			each.update(time + i);
		});
		clouds.forEach((puff, i) => {
			// Drifting to and fro keeps every cloud inside the frame.
			puff.position.x = starts[i] + Math.sin(time * (0.11 + i * 0.03) + i * 2) * 0.8;
		});
		lamps.forEach((lamp, i) => {
			lamp.rotation.z = Math.sin(time * 1.4 + i * 1.6) * 0.14;
		});
		heaven.scale.setScalar(1 + Math.sin(time * 1.2) * 0.02);
		crest.rotation.y = time * 1.2;
		wings.update(time);
		vapour.update(time);
		party.update(time);
		for (const each of stalls) {
			const goal = each.slug === hovered ? 1.09 : 1;
			each.group.scale.setScalar(THREE.MathUtils.lerp(each.group.scale.x, goal, 0.25));
		}
		camera.position.set(
			camera.position.x + (lean * 0.9 - camera.position.x) * 0.06,
			view.home.y,
			view.home.z
		);
		camera.lookAt(view.look);
	};

	const stage = mountStage(canvas, {
		scene,
		camera,
		update,
		frame: (aspect) => (view = fit(camera, aspect))
	});

	let paused = false;
	const ray = new THREE.Raycaster();
	const under = (event: PointerEvent | MouseEvent) => {
		const bounds = canvas.getBoundingClientRect();
		ray.setFromCamera(
			new THREE.Vector2(
				((event.clientX - bounds.left) / bounds.width) * 2 - 1,
				-((event.clientY - bounds.top) / bounds.height) * 2 + 1
			),
			camera
		);
		// People first: the box around a stall would otherwise hide whoever stands at it.
		const found = (
			ray.intersectObjects(hits)[0] ?? ray.intersectObjects(stalls.map((each) => each.hit))[0]
		)?.object;
		return found?.userData as { slug?: string; member?: number } | undefined;
	};
	const move = (event: PointerEvent) => {
		lean = event.clientX / window.innerWidth - 0.5;
		const found = under(event);
		canvas.style.cursor = found ? 'pointer' : '';
		if (found?.slug === hovered) return;
		hovered = found?.slug;
		stage.redraw();
	};
	let leaving: ReturnType<typeof setTimeout> | undefined;
	const click = (event: MouseEvent) => {
		const found = under(event);
		if (!found) return;
		if (found.slug !== undefined) {
			const spot = stalls.find((each) => each.slug === found.slug)!;
			if (!paused) party.burst(spot.group.position.clone().setY(1.6));
			stage.redraw();
			// A moment of stars before the page changes.
			clearTimeout(leaving);
			leaving = setTimeout(() => onPick(spot.slug), 420);
			return;
		}
		const index = found.member!;
		const member = members[index];
		happy = { member: index, until: clock + 1.8, dance: !happy.dance };
		const above = member.figure.root.position.clone();
		above.y += 2.5 * member.figure.root.scale.y;
		if (!paused) party.burst(above);
		above.project(camera);
		onSay({
			text: member.lines[Math.floor(clock) % member.lines.length],
			x: (above.x + 1) / 2,
			y: (1 - above.y) / 2
		});
		stage.redraw();
	};
	canvas.addEventListener('pointermove', move, { passive: true });
	canvas.addEventListener('click', click);

	return {
		setPaused(value: boolean) {
			paused = value;
			// Stars caught mid-air would hang there while everything stands still.
			if (value) party.root.visible = false;
			stage.setPaused(value);
			if (value) stage.redraw();
		},
		destroy() {
			clearTimeout(leaving);
			canvas.removeEventListener('pointermove', move);
			canvas.removeEventListener('click', click);
			stage.destroy();
		}
	};
}
