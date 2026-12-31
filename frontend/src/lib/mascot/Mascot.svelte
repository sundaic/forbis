<!-- A still picture of a cast member: no WebGL, safe on any page. -->
<script lang="ts">
	import type { Pose } from './poses.js';

	let { pose, class: className = 'size-32' }: { pose: Pose; class?: string } = $props();
</script>

<img
	src={`/mascot/${pose}.webp`}
	alt=""
	width="480"
	height="480"
	loading="lazy"
	class={['mascot pointer-events-none shrink-0 select-none', className]}
/>
