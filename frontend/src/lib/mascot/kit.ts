/** Toon paint, ink lines, shapes, and the baking that keeps a crowd cheap to draw. */
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const SKIN = 0xf6c7a0;
export const INK = 0x26221f;
export const GOLD = 0xf2b632;
export const GREEN = 0x0f6b4f;
export const WHITE = 0xfdfaf0;
export const WOOD = 0xa9714a;
const LINE = 0.022;

/** Three flat tones: the drawn, cartoon look. */
export const ramp = (() => {
	const texture = new THREE.DataTexture(new Uint8Array([150, 215, 255]), 3, 1, THREE.RedFormat);
	texture.needsUpdate = true;
	return texture;
})();

const materials = new Map<number, THREE.MeshToonMaterial>();
/** One material for every flat colour after baking: the colour moves into the vertices. */
const painted = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: ramp });

export function toon(color: number) {
	let material = materials.get(color);
	if (!material) {
		material = new THREE.MeshToonMaterial({ color, gradientMap: ramp });
		materials.set(color, material);
	}
	return material;
}

const outline = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
// Pushes the back faces out along their normals, so the line has one width on any shape.
outline.onBeforeCompile = (shader) => {
	shader.vertexShader = shader.vertexShader.replace(
		'#include <begin_vertex>',
		`vec3 transformed = vec3(position) + normalize(normal) * ${LINE};`
	);
};

export type Place = [x: number, y: number, z: number];

/** A toon mesh with its ink line. */
export function part(
	parent: THREE.Object3D,
	geometry: THREE.BufferGeometry,
	color: number | THREE.Material,
	position: Place = [0, 0, 0],
	{ line = true, scale }: { line?: boolean; scale?: Place } = {}
) {
	const mesh = new THREE.Mesh(geometry, typeof color === 'number' ? toon(color) : color);
	mesh.position.set(...position);
	if (scale) mesh.scale.set(...scale);
	if (line) mesh.add(new THREE.Mesh(geometry, outline));
	parent.add(mesh);
	return mesh;
}

/** Turns a shell inside out and grows it: the ink line, without a second draw call. */
function inkShell(geometry: THREE.BufferGeometry) {
	const position = geometry.attributes.position;
	const normal = geometry.attributes.normal;
	for (let i = 0; i < position.count; i++) {
		position.setXYZ(
			i,
			position.getX(i) + normal.getX(i) * LINE,
			position.getY(i) + normal.getY(i) * LINE,
			position.getZ(i) + normal.getZ(i) * LINE
		);
	}
	for (const attribute of Object.values(geometry.attributes)) {
		const { array, itemSize } = attribute as THREE.BufferAttribute;
		for (let i = 0; i < attribute.count; i += 3) {
			for (let k = 0; k < itemSize; k++) {
				const b = (i + 1) * itemSize + k;
				const c = (i + 2) * itemSize + k;
				[array[b], array[c]] = [array[c], array[b]];
			}
		}
	}
}

function paint(geometry: THREE.BufferGeometry, { r, g, b }: THREE.Color) {
	const colors = new Float32Array(geometry.attributes.position.count * 3);
	for (let i = 0; i < colors.length; i += 3) colors.set([r, g, b], i);
	geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
}

/**
 * Merges the fixed meshes of a group into one per material, so a character costs a few draw calls
 * instead of dozens. Nested groups (joints, eyes) keep moving on their own and are left alone.
 */
export function bake(group: THREE.Group) {
	group.updateMatrixWorld(true);
	const toGroup = group.matrixWorld.clone().invert();
	const byMaterial = new Map<THREE.Material, THREE.BufferGeometry[]>();
	const merged: THREE.Object3D[] = [];
	const collect = (object: THREE.Object3D) => {
		if (!(object instanceof THREE.Mesh)) return false;
		const mesh = object as THREE.Mesh<THREE.BufferGeometry, THREE.Material | THREE.Material[]>;
		if (Array.isArray(mesh.material)) return false;
		const geometry = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone();
		geometry.applyMatrix4(toGroup.clone().multiply(mesh.matrixWorld));
		let material = mesh.material;
		if (material === outline) {
			inkShell(geometry);
			paint(geometry, outline.color);
			material = painted;
		} else if (material instanceof THREE.MeshToonMaterial && !material.map) {
			paint(geometry, material.color);
			material = painted;
		}
		const list = byMaterial.get(material) ?? [];
		list.push(geometry);
		byMaterial.set(material, list);
		mesh.children.forEach(collect);
		return true;
	};
	for (const child of group.children) if (collect(child)) merged.push(child);
	group.remove(...merged);
	for (const [material, geometries] of byMaterial) {
		group.add(new THREE.Mesh(mergeGeometries(geometries), material));
		for (const geometry of geometries) geometry.dispose();
	}
}

export const ball = (radius: number) => new THREE.SphereGeometry(radius, 14, 10);
export const capsule = (radius: number, length: number) =>
	new THREE.CapsuleGeometry(radius, length, 2, 8);
export const box = (w: number, h: number, d: number, r = 0.04) =>
	new RoundedBoxGeometry(w, h, d, 1, r);
export const rod = (radius: number, height: number) =>
	new THREE.CylinderGeometry(radius, radius, height, 10);
/** A surface of revolution from [radius, height] pairs, bottom to top. */
export const turned = (profile: [number, number][], segments = 16) =>
	new THREE.LatheGeometry(
		profile.map(([radius, height]) => new THREE.Vector2(radius, height)),
		segments
	);

/** The eight-pointed star of the logo, as a small badge. */
export function star(radius: number, depth = radius * 0.4) {
	const inner = (radius * Math.cos(Math.PI / 4)) / Math.cos(Math.PI / 8);
	const points = Array.from({ length: 16 }, (_, i) => {
		const angle = (i * Math.PI) / 8;
		const length = i % 2 ? inner : radius;
		return new THREE.Vector2(Math.cos(angle) * length, Math.sin(angle) * length);
	});
	const geometry = new THREE.ExtrudeGeometry(new THREE.Shape(points), {
		depth,
		bevelEnabled: false
	});
	geometry.center();
	return geometry;
}
