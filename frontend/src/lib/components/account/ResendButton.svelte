<!-- Counts down with JavaScript; without it the button stays enabled and the API refuses early asks. -->
<script lang="ts">
	import { Button } from '#lib/components/ui/button/index.js';

	let { seconds = 60, sent }: { seconds?: number; sent: unknown } = $props();

	let left = $state(0);

	$effect(() => {
		// A new `form` object after each request restarts the countdown.
		void sent;
		const until = Date.now() + seconds * 1000;
		const tick = () => (left = Math.max(0, Math.ceil((until - Date.now()) / 1000)));
		tick();
		const timer = setInterval(tick, 1000);
		return () => clearInterval(timer);
	});
</script>

<Button type="submit" variant="link" class="min-h-11" disabled={left > 0}>Kirim ulang kode</Button>
<p class="text-sm text-muted-foreground">
	{left > 0 ? `Bisa kirim ulang dalam ${left} detik` : `Jeda kirim ulang ${seconds} detik`}
</p>
