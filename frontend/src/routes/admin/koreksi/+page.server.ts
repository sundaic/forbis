import { financeCreateAdjustment, financeListAdjustments, type Account } from '#lib/api/index.js';
import { ACCOUNTS } from '#lib/components/admin-money/accounts.js';
import { listParams, numeric, review, rupiah } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, int, period } = listParams(event.url);
	const query = {
		...period,
		account: get('account') as Account | undefined,
		business: int('business')
	};
	return unwrap(await financeListAdjustments({ client: apiClient(event), query }));
};

export const actions: Actions = {
	adjust: async (event) => {
		const form = await event.request.formData();
		const account = text(form, 'account') as Account;
		const business_id = text(form, 'business_id') ? numeric(form, 'business_id') : null;
		if (!form.has('confirm')) {
			return review(
				'adjust',
				'Tambahkan koreksi ke buku besar',
				[
					['Nominal', rupiah(form, 'amount')],
					['Akun tujuan', ACCOUNTS[account] ?? '-'],
					['Usaha', business_id ? `#${business_id}` : '-'],
					['Referensi', text(form, 'reference') ?? '-'],
					['Keterangan', text(form, 'note') ?? '-']
				],
				form
			);
		}
		const result = await financeCreateAdjustment({
			client: apiClient(event),
			body: {
				account,
				business_id,
				amount: numeric(form, 'amount'),
				reference: text(form, 'reference') ?? '',
				note: text(form, 'note') ?? ''
			}
		});
		if (result.error) return failed(result, form);
		return { success: 'Koreksi tercatat.' };
	}
};
