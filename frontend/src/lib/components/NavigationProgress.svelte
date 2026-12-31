<script lang="ts">
	import { navigating } from '$app/state';
</script>

{#if navigating.to}
	<div class="nav-progress" role="progressbar" aria-label="Memuat halaman"></div>
{/if}
