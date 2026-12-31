<script lang="ts">
	import { onMount } from 'svelte';
	import { poses } from '#lib/mascot/poses.js';

	let shots = $state<{ name: string; url: string }[]>([]);

	onMount(async () => {
		const [{ portrait }, { createRenderer }] = await Promise.all([
			import('#lib/mascot/scenes.js'),
			import('#lib/mascot/stage.js')
		]);
		const canvas = document.createElement('canvas');
		const renderer = createRenderer(canvas);
		renderer.setPixelRatio(1);
		renderer.setSize(480, 480, false);
		shots = poses.map(({ name, who, action, at }) => {
			const { scene, camera, update } = portrait(who, action);
			update(at);
			renderer.render(scene, camera);
			return { name, url: canvas.toDataURL('image/webp', 0.9) };
		});
		renderer.dispose();
		renderer.forceContextLoss();
	});
</script>

<h1 class="text-xl font-bold">Gambar maskot</h1>
<ul class="grid grid-cols-2 gap-2 sm:grid-cols-4">
	{#each shots as shot (shot.name)}
		<li class="rounded-xl border bg-card p-2 text-center text-xs">
			<img src={shot.url} alt={shot.name} data-name={shot.name} width="480" height="480" />
			{shot.name}
		</li>
	{/each}
</ul>
