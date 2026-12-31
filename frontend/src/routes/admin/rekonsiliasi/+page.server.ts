import { financeCreateReconciliation, financeListReconciliations } from '#lib/api/index.js';
import { listParams, numeric } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import { formatRupiah } from '#lib/format.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) =>
	unwrap(
		await financeListReconciliations({
			client: apiClient(event),
			query: listParams(event.url).period
		})
	);

export const actions: Actions = {
	reconcile: async (event) => {
		const form = await event.request.formData();
		const result = await financeCreateReconciliation({
			client: apiClient(event),
			body: {
				buatqris_balance: numeric(form, 'buatqris_balance'),
				bank_balance: numeric(form, 'bank_balance'),
				in_transit: numeric(form, 'in_transit'),
				note: text(form, 'note') ?? null
			}
		});
		if (!result.data) return failed(result, form);
		const { difference, expected } = result.data.data;
		if (difference === 0) return { success: 'Cocok, selisih nol. Pencairan bisa dilakukan.' };
		return {
			message: `Tercatat, tapi selisih ${formatRupiah(difference)} dari seharusnya ${formatRupiah(expected)}. Pencairan ditahan sampai selisihnya nol.`
		};
	}
};
