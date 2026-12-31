import { redirect } from '@sveltejs/kit';
import {
	financeCreatePayout,
	financeEligiblePayouts,
	financeHoldBusinessPayouts,
	financeListPayouts,
	financeReleaseBusinessPayouts,
	type PayoutStatus
} from '#lib/api/index.js';
import { listParams, numeric, review, rupiah } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const { get, int, period } = listParams(event.url);
	const query = {
		...period,
		status: get('status') as PayoutStatus | undefined,
		business: int('business')
	};
	const [eligible, payouts] = await Promise.all([
		financeEligiblePayouts({ client, query: { per_page: 50 } }),
		financeListPayouts({ client, query })
	]);
	return { eligible: unwrap(eligible), payouts: unwrap(payouts) };
};

export const actions: Actions = {
	create: async (event) => {
		const form = await event.request.formData();
		if (!form.has('confirm')) {
			return review(
				'create',
				'Catat pencairan dan potong saldo penjual',
				[
					['Usaha', text(form, 'name') ?? '-'],
					['Nominal ditransfer', rupiah(form, 'amount')],
					['Biaya transfer', rupiah(form, 'bank_fee')],
					['Rekening tujuan', text(form, 'destination') ?? '-']
				],
				form
			);
		}
		const result = await financeCreatePayout({
			client: apiClient(event),
			body: {
				business_id: numeric(form, 'business_id'),
				amount: numeric(form, 'amount'),
				bank_fee: numeric(form, 'bank_fee')
			}
		});
		if (!result.data) return failed(result, form);
		const { id, business_id } = result.data.data;
		// The detail page is where the transfer is made and proven.
		redirect(303, `/admin/pencairan/${id}?usaha=${business_id}`);
	},
	hold: async (event) => {
		const form = await event.request.formData();
		const release = form.get('mode') === 'release';
		const call = release ? financeReleaseBusinessPayouts : financeHoldBusinessPayouts;
		const result = await call({
			client: apiClient(event),
			path: { business_id: numeric(form, 'business_id') },
			body: { reason: text(form, 'reason') ?? '' }
		});
		if (result.error) return failed(result, form);
		return { success: release ? 'Penahanan dilepas.' : 'Pencairan usaha ini ditahan.' };
	}
};
