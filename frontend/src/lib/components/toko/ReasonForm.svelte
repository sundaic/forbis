<script lang="ts">
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';
	import Confirm from './Confirm.svelte';

	let {
		action,
		label,
		warning,
		form
	}: { action: string; label: string; warning: string; form: FormState | null } = $props();
</script>

<Confirm {label} {warning}>
	<form method="POST" {action} {@attach enhance(busy)} class="flex flex-col gap-3">
		<Field
			name="reason"
			id={`reason-${action.slice(2)}`}
			label="Alasan"
			multiline
			rows={3}
			value={form?.values?.reason ?? ''}
			error={form?.errors?.reason}
			required
			minlength={3}
			maxlength={500}
		/>
		<Button type="submit" variant="destructive">{label}</Button>
	</form>
</Confirm>
