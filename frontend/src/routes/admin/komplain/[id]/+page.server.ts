import {
	supportAdminDecideDispute,
	supportAdminGetDispute,
	type Resolution
} from '#lib/api/index.js';
import { formatRupiah } from '#lib/format.js';
import { numeric, review } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const path = { dispute_id: Number(event.params.id) };
	return { dispute: unwrap(await supportAdminGetDispute({ client: apiClient(event), path })).data };
};

export const actions: Actions = {
	decide: async (event) => {
		const form = await event.request.formData();
		const resolution = text(form, 'resolution') as Resolution;
		const fault = text(form, 'fault') as 'seller' | 'platform' | undefined;
		const reason = text(form, 'reason') ?? '';
		if (!form.has('confirm')) {
			const refund = resolution === 'refund';
			return review(
				'decide',
				refund ? 'Kembalikan dana ke pembeli' : 'Lanjutkan pesanan tanpa refund',
				[
					['Nominal dibayar', formatRupiah(numeric(form, 'paid'))],
					['Tujuan', text(form, refund ? 'buyer' : 'seller') ?? (refund ? 'Pembeli' : 'Penjual')],
					['Pihak bersalah', fault === 'seller' ? 'Penjual' : fault ? 'Forbis' : '-'],
					['Alasan', reason]
				],
				form
			);
		}
		const result = await supportAdminDecideDispute({
			client: apiClient(event),
			path: { dispute_id: Number(event.params.id) },
			body: { resolution, fault: fault ?? null, reason }
		});
		if (result.error) return failed(result, form);
		return { success: 'Komplain sudah diputuskan.' };
	}
};
