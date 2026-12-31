<!--
  Label, control, hint and server error in one block.
  Default control is an <input>; pass `multiline`, or `options` for a <select>,
  or a children snippet (it receives the attributes to spread on the control).
-->
<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { HTMLInputAttributes, HTMLTextareaAttributes } from 'svelte/elements';

	type Props = Omit<HTMLInputAttributes, 'children' | 'value'> & {
		value?: string | number | null;
		name: string;
		label: string;
		hint?: string;
		error?: string;
		multiline?: boolean;
		rows?: HTMLTextareaAttributes['rows'];
		options?: readonly { value: string; label: string }[];
		/** Shows "(opsional)"; defaults to not `required`. */
		optional?: boolean;
		children?: Snippet<[Record<string, unknown>]>;
	};

	let {
		name,
		label,
		hint,
		error,
		multiline = false,
		rows = 4,
		options,
		children,
		optional,
		value,
		id = name,
		class: className,
		...rest
	}: Props = $props();

	const control =
		'w-full rounded-xl border border-input bg-card px-3 py-2 text-base transition outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/30 aria-invalid:border-destructive disabled:opacity-60';
	const describedBy = $derived(
		[hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined
	);
	const attributes = $derived({
		id,
		name,
		class: [control, className],
		'aria-invalid': error ? true : undefined,
		'aria-describedby': describedBy
	});
</script>

<div class="flex flex-col gap-1.5">
	<label for={id} class="text-sm font-semibold">
		{label}
		{#if optional ?? !rest.required}
			<span class="ml-1 font-normal text-muted-foreground">(opsional)</span>
		{/if}
	</label>
	{#if children}
		{@render children(attributes)}
	{:else if options}
		<select {...attributes} required={rest.required} disabled={rest.disabled}>
			{#each options as option (option.value)}
				<option value={option.value} selected={option.value === value}>{option.label}</option>
			{/each}
		</select>
	{:else if multiline}
		<textarea {...attributes} {...rest as unknown as HTMLTextareaAttributes} {rows}
			>{value}</textarea
		>
	{:else}
		<input {...rest} {...attributes} {value} />
	{/if}
	{#if hint}<p id="{id}-hint" class="text-sm text-muted-foreground">{hint}</p>{/if}
	{#if error}<p id="{id}-error" class="text-sm font-medium text-destructive">{error}</p>{/if}
</div>
