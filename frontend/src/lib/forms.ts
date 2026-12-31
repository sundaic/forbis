import type { SubmitFunction } from '$app/forms';
import { dismissErrors, toast } from './toast.svelte.js';

/** Shape of `form` after a failed action (see lib/server/form.ts). */
export interface FormState {
	code?: string;
	message?: string;
	errors?: Record<string, string>;
	values?: Record<string, string>;
}

/**
 * `{@attach enhance(busy)}`: spinner and no second click while sending; keeps what was typed when
 * the request never got through, and moves to the first wrong field when it was refused.
 */
export const busy: SubmitFunction = ({ formElement, submitter }) => {
	const button = (submitter ??
		formElement.querySelector('button[type="submit"]')) as HTMLButtonElement | null;
	dismissErrors();
	button?.setAttribute('aria-busy', 'true');
	// Disabling immediately would drop the button's name/value from the submission.
	queueMicrotask(() => button && (button.disabled = true));
	return async ({ result, update }) => {
		if (result.type === 'error') {
			toast('Gagal mengirim. Periksa koneksi, lalu coba lagi.');
		} else {
			await update({ reset: false });
			if (result.type === 'failure') {
				formElement.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
			}
		}
		if (button) {
			button.disabled = false;
			button.removeAttribute('aria-busy');
		}
	};
};
