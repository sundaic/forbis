import { fail, type RequestEvent } from '@sveltejs/kit';
import type { Client } from '#lib/api/client/index.js';
import { paymentConfirmManual } from '#lib/api/index.js';
import { formatRupiah } from '#lib/format.js';
import { apiClient } from './api.js';
import { failed, file, formValues, text, upload } from './form.js';

/** A step shown before anything irreversible; confirming re-posts `hidden` to `?/action`. */
export interface Review {
	action: string;
	title: string;
	rows: [label: string, value: string][];
	hidden: Record<string, string>;
}

export function review(
	action: string,
	title: string,
	rows: Review['rows'],
	form: FormData,
	extra: Record<string, number | string> = {}
): { review: Review } {
	const added = Object.fromEntries(Object.entries(extra).map(([k, v]) => [k, String(v)]));
	return { review: { action, title, rows, hidden: { ...formValues(form), ...added } } };
}

/** A number field; NaN reaches the API as null and is rejected there with a message. */
export const numeric = (form: FormData, name: string): number => Number(text(form, name));

/** Rupiah for a review row, from a number field. */
export const rupiah = (form: FormData, name: string): string =>
	formatRupiah(numeric(form, name) || 0);

/** Filters that live in the URL; empty means not filtered. */
export function listParams(url: URL) {
	const get = (name: string) => url.searchParams.get(name)?.trim() || undefined;
	const int = (name: string) => {
		const value = Number(get(name));
		return Number.isSafeInteger(value) && value > 0 ? value : undefined;
	};
	return { get, int, period: { page: int('page') ?? 1, from: get('from'), to: get('to') } };
}

/** Uploads a proof so the confirm step only has to carry its id. */
export async function uploadProof(client: Client, form: FormData, name: string) {
	const content = file(form, name);
	if (!content) {
		const message = 'Pilih berkas bukti transfer dulu.';
		return {
			failure: fail(422, { message, errors: { [name]: message }, values: formValues(form) })
		};
	}
	const result = await upload(client, content, 'bukti');
	if (!result.data) return { failure: failed(result, form) };
	return { id: result.data.data.file_id };
}

/** `?/confirmManual`, shared by the payments and the payment-proof pages. */
export async function confirmManual(event: RequestEvent) {
	const form = await event.request.formData();
	const client = apiClient(event);
	const payment_id = numeric(form, 'payment_id');
	if (!form.has('confirm')) {
		const proof = await uploadProof(client, form, 'proof');
		if (proof.failure) return proof.failure;
		return review(
			'confirmManual',
			`Tandai pembayaran #${payment_id} LUNAS`,
			[
				['Nominal diterima', rupiah(form, 'amount_received')],
				['Nomor referensi', text(form, 'manual_ref') ?? '-']
			],
			form,
			{ proof_file_id: proof.id }
		);
	}
	const result = await paymentConfirmManual({
		client,
		path: { payment_id },
		body: {
			manual_ref: text(form, 'manual_ref') ?? '',
			amount_received: numeric(form, 'amount_received'),
			proof_file_id: numeric(form, 'proof_file_id')
		}
	});
	if (result.error) return failed(result, form);
	return { success: `Pembayaran #${payment_id} sudah ditandai lunas.` };
}
