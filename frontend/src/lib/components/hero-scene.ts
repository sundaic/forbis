import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const FLOOR = -1.5;
const CARD = 1.38;

/** A square canvas painted by `paint`, as a texture. */
function canvasTexture(size: number, paint: (context: CanvasRenderingContext2D) => void) {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = size;
	paint(canvas.getContext('2d')!);
	const texture = new THREE.CanvasTexture(canvas);
	texture.anisotropy = 8;
	return texture;
}

/** A photo with rounded corners. */
async function photoTexture(url: string) {
	const image = new Image();
	image.src = url;
	await image.decode();
	const texture = canvasTexture(600, (context) => {
		context.beginPath();
		context.roundRect(0, 0, 600, 600, 56);
		context.clip();
		context.drawImage(image, 0, 0, 600, 600);
	});
	texture.colorSpace = THREE.SRGBColorSpace;
	return texture;
}

/** Soft round spot: contact shadows and dust. */
function softDot(color: string) {
	return canvasTexture(128, (context) => {
		const gradient = context.createRadialGradient(64, 64, 0, 64, 64, 64);
		gradient.addColorStop(0, `rgba(${color}, 1)`);
		gradient.addColorStop(0.45, `rgba(${color}, 0.45)`);
		gradient.addColorStop(1, `rgba(${color}, 0)`);
		context.fillStyle = gradient;
		context.fillRect(0, 0, 128, 128);
	});
}

/** Height map of the engraving: rings, rays and beads around the centre. */
function engraving() {
	return canvasTexture(1024, (context) => {
		context.fillStyle = '#808080';
		context.fillRect(0, 0, 1024, 1024);
		context.translate(512, 512);
		context.strokeStyle = '#202020';
		context.fillStyle = '#f0f0f0';
		for (const radius of [215, 232, 355, 372]) {
			context.lineWidth = 7;
			context.beginPath();
			context.arc(0, 0, radius, 0, Math.PI * 2);
			context.stroke();
		}
		for (let i = 0; i < 16; i++) {
			context.rotate(Math.PI / 8);
			context.lineWidth = 6;
			context.beginPath();
			context.moveTo(240, 0);
			context.quadraticCurveTo(295, 48, 350, 0);
			context.quadraticCurveTo(295, -48, 240, 0);
			context.stroke();
		}
		for (let i = 0; i < 48; i++) {
			context.rotate(Math.PI / 24);
			context.beginPath();
			context.arc(398, 0, 9, 0, Math.PI * 2);
			context.fill();
		}
	});
}

/** Outline of the logo's eight-pointed star (two squares, one turned 45 degrees). */
function starShape(radius: number): THREE.Shape {
	const inner = (radius * Math.cos(Math.PI / 4)) / Math.cos(Math.PI / 8);
	const points = Array.from({ length: 16 }, (_, i) => {
		const angle = (i * Math.PI) / 8;
		const length = i % 2 ? inner : radius;
		return new THREE.Vector2(Math.cos(angle) * length, Math.sin(angle) * length);
	});
	return new THREE.Shape(points);
}

function extrudedStar(radius: number, depth: number, bevel: number) {
	const geometry = new THREE.ExtrudeGeometry(starShape(radius), {
		depth,
		bevelEnabled: true,
		bevelThickness: bevel,
		bevelSize: bevel,
		bevelSegments: 8
	});
	geometry.center();
	return geometry;
}

/** A gold medallion with a green enamel heart, like a piece of jewellery. */
function medallion(): THREE.Group {
	const bump = engraving();
	// Cap UVs are in scene units, so fit the 2.5-unit face to the texture.
	bump.repeat.set(1 / 2.5, 1 / 2.5);
	bump.offset.set(0.5, 0.5);
	const gold = new THREE.MeshPhysicalMaterial({
		color: 0xf2b84b,
		metalness: 1,
		roughness: 0.24,
		clearcoat: 0.4,
		clearcoatRoughness: 0.2
	});
	const engraved = gold.clone();
	engraved.bumpMap = bump;
	engraved.bumpScale = 6;
	const enamel = new THREE.MeshPhysicalMaterial({
		color: 0x0d5c42,
		metalness: 0.1,
		roughness: 0.18,
		clearcoat: 1,
		clearcoatRoughness: 0.06
	});

	const group = new THREE.Group();
	// ExtrudeGeometry groups: 0 = faces, 1 = sides and bevel.
	const body = new THREE.Mesh(extrudedStar(1.18, 0.2, 0.08), [engraved, gold]);
	const heart = new THREE.Mesh(extrudedStar(0.44, 0.36, 0.05), [enamel, gold]);
	const bead = new THREE.Mesh(new THREE.SphereGeometry(0.11, 32, 24), gold);
	bead.scale.z = 0.6;
	for (const side of [1, -1]) {
		const rim = new THREE.Mesh(new THREE.TorusGeometry(0.53, 0.035, 20, 96), gold);
		rim.position.z = side * 0.19;
		const pin = bead.clone();
		pin.position.z = side * 0.26;
		group.add(rim, pin);
	}
	const orbit = new THREE.Mesh(new THREE.TorusGeometry(1.72, 0.014, 12, 180), gold);
	orbit.rotation.x = Math.PI / 2.25;
	group.add(body, heart, orbit);
	return group;
}

/** A thick glossy tile carrying a product photo. */
function tile(photo: THREE.Texture): THREE.Group {
	const group = new THREE.Group();
	const porcelain = new THREE.MeshPhysicalMaterial({
		color: 0xfbf7ea,
		roughness: 0.3,
		clearcoat: 1,
		clearcoatRoughness: 0.15
	});
	const slab = new THREE.Mesh(new RoundedBoxGeometry(CARD, CARD, 0.14, 5, 0.07), porcelain);
	const print = new THREE.Mesh(
		new THREE.PlaneGeometry(CARD - 0.1, CARD - 0.1),
		new THREE.MeshPhysicalMaterial({
			map: photo,
			// Mostly self-lit so the product keeps its real colours; the coat adds the glare.
			color: 0x1c1c1c,
			emissive: 0xffffff,
			emissiveMap: photo,
			emissiveIntensity: 0.92,
			roughness: 0.55,
			clearcoat: 0.6,
			clearcoatRoughness: 0.05,
			envMapIntensity: 0.35,
			transparent: true
		})
	);
	print.position.z = 0.072;
	group.add(slab, print);
	return group;
}

function contactShadow(map: THREE.Texture) {
	const shadow = new THREE.Mesh(
		new THREE.PlaneGeometry(1, 1),
		new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false })
	);
	shadow.rotation.x = -Math.PI / 2;
	shadow.position.y = FLOOR;
	return shadow;
}

/** Wider, darker-fading shadow the higher the object floats. */
function placeShadow(
	shadow: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>,
	object: THREE.Object3D,
	width: number
) {
	const height = object.position.y - FLOOR;
	shadow.position.x = object.position.x;
	shadow.position.z = object.position.z;
	shadow.scale.set(width * (0.85 + height * 0.15), width * (0.75 + height * 0.15), 1);
	shadow.material.opacity = Math.max(0.25, 1 - height * 0.2);
}

function dust(count: number, map: THREE.Texture): THREE.Points {
	const positions = new Float32Array(count * 3);
	// Golden-angle spiral: evenly spread without randomness, identical on every visit.
	for (let i = 0; i < count; i++) {
		const angle = i * 2.399963;
		const radius = 1.4 + (i / count) * 3.4;
		positions.set(
			[Math.cos(angle) * radius, Math.sin(i * 0.71) * 2.4, Math.sin(angle) * radius],
			i * 3
		);
	}
	const geometry = new THREE.BufferGeometry();
	geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
	return new THREE.Points(
		geometry,
		new THREE.PointsMaterial({
			map,
			size: 0.09,
			transparent: true,
			opacity: 0.8,
			depthWrite: false,
			blending: THREE.AdditiveBlending
		})
	);
}

/**
 * Draws the hero into `canvas` and animates it while on screen.
 * Returns a cleanup function. Throws when WebGL is unavailable.
 */
export async function mountHeroScene(canvas: HTMLCanvasElement, photos: string[]) {
	const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
	renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
	// Khronos neutral: highlights roll off without shifting product colours.
	renderer.toneMapping = THREE.NeutralToneMapping;

	const scene = new THREE.Scene();
	const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 50);

	// Reflections come from a generated studio room: no image to download.
	const pmrem = new THREE.PMREMGenerator(renderer);
	const room = new RoomEnvironment();
	const environment = pmrem.fromScene(room, 0.04).texture;
	scene.environment = environment;
	scene.environmentIntensity = 0.85;
	room.dispose();
	pmrem.dispose();

	const key = new THREE.DirectionalLight(0xffedc2, 2.2);
	key.position.set(3, 4, 5);
	const rim = new THREE.PointLight(0x8ff0cc, 16);
	rim.position.set(-3, -0.5, 1.5);
	scene.add(key, rim);

	const shadowMap = softDot('0, 8, 5');
	const centre = medallion();
	const centreShadow = contactShadow(shadowMap);
	const sparks = dust(110, softDot('255, 232, 170'));
	scene.add(centre, centreShadow, sparks);

	const loaded = await Promise.allSettled(photos.map(photoTexture));
	const cards = loaded.flatMap((result) => {
		if (result.status !== 'fulfilled') return [];
		const card = tile(result.value);
		const shadow = contactShadow(shadowMap);
		scene.add(card, shadow);
		return [{ card, shadow }];
	});

	const pointer = { x: 0, y: 0 };
	const follow = (event: PointerEvent) => {
		pointer.x = event.clientX / window.innerWidth - 0.5;
		pointer.y = event.clientY / window.innerHeight - 0.5;
	};
	window.addEventListener('pointermove', follow, { passive: true });

	const draw = (time: number) => {
		const t = time / 1000;
		centre.position.y = Math.sin(t * 0.8) * 0.08;
		// Sways instead of spinning, so the engraving stays in view.
		centre.rotation.y = Math.sin(t * 0.5) * 0.75;
		centre.rotation.x = Math.sin(t * 0.37) * 0.18;
		centre.rotation.z = t * 0.06;
		placeShadow(centreShadow, centre, 2.3);
		sparks.rotation.y = t * 0.04;

		cards.forEach(({ card, shadow }, index) => {
			const angle = t * 0.2 + (index / cards.length) * Math.PI * 2;
			card.position.set(
				Math.cos(angle) * 2.6,
				Math.sin(angle * 2 + index) * 0.4 + 0.05,
				Math.sin(angle) * 1.5
			);
			// Mostly facing the viewer, turned just enough to show the edge.
			card.rotation.set(Math.sin(t * 0.6 + index) * 0.08, -Math.cos(angle) * 0.45, 0);
			placeShadow(shadow, card, 1.5);
		});

		camera.position.x += (pointer.x * 1.6 - camera.position.x) * 0.05;
		camera.position.y += (1.7 - pointer.y * 1.2 - camera.position.y) * 0.05;
		camera.lookAt(0, -0.2, 0);
		renderer.render(scene, camera);
	};

	const resize = () => {
		const { clientWidth: width, clientHeight: height } = canvas;
		if (!width || !height) return;
		renderer.setSize(width, height, false);
		camera.aspect = width / height;
		// Keep the whole orbit in view on narrow screens.
		camera.position.z = Math.max(7.4, 10.2 / camera.aspect);
		camera.updateProjectionMatrix();
		draw(performance.now());
	};
	const sizes = new ResizeObserver(resize);
	sizes.observe(canvas);
	resize();

	// Stops the loop while scrolled away; the browser already stops it for hidden tabs.
	const visibility = new IntersectionObserver(([entry]) => {
		renderer.setAnimationLoop(entry.isIntersecting ? draw : null);
	});
	visibility.observe(canvas);

	return () => {
		renderer.setAnimationLoop(null);
		sizes.disconnect();
		visibility.disconnect();
		window.removeEventListener('pointermove', follow);
		scene.traverse((object) => {
			if (object instanceof THREE.Mesh || object instanceof THREE.Points) {
				const { geometry, material } = object as THREE.Mesh<
					THREE.BufferGeometry,
					THREE.Material | THREE.Material[]
				>;
				geometry.dispose();
				for (const each of [material].flat()) {
					const { map, bumpMap } = each as THREE.MeshPhysicalMaterial;
					map?.dispose();
					bumpMap?.dispose();
					each.dispose();
				}
			}
		});
		environment.dispose();
		renderer.dispose();
	};
}
