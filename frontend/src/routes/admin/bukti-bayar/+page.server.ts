import { paymentAdminListProofs, paymentRejectProof } from '#lib/api/index.js';
import { confirmManual, listParams, numeric } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { period } = listParams(event.url);
	// The queue of undecided proofs is what this page is for; "semua" shows the history.
	const chosen = event.url.searchParams.get('status') ?? 'menunggu';
	const status = (['menunggu', 'diterima', 'ditolak'] as const).find((value) => value === chosen);
	const query = { page: period.page, status };
	return unwrap(await paymentAdminListProofs({ client: apiClient(event), query }));
};

export const actions: Actions = {
	confirmManual,
	reject: async (event) => {
		const form = await event.request.formData();
		const result = await paymentRejectProof({
			client: apiClient(event),
			path: { proof_id: numeric(form, 'proof_id') },
			body: { reason: text(form, 'reason') ?? '' }
		});
		if (result.error) return failed(result, form);
		return { success: 'Bukti ditolak dan pembeli sudah dikabari.' };
	}
};
