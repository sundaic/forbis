import type { FormState } from '#lib/forms.js';

/** `form` of an admin page: which form answered, and how. */
export type AdminForm = FormState & { id?: string; success?: string };
