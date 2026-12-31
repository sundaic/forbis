import { supportAdminGetSettings, supportAdminUpdateSettings } from '#lib/api/index.js';
import { act } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await supportAdminGetSettings({ client: apiClient(event) });
	return { settings: unwrap(result).data };
};

/** An emptied number field is left unchanged. */
const whole = (form: FormData, name: string) => {
	const value = text(form, name);
	return value === undefined ? undefined : Number(value);
};

export const actions: Actions = {
	save: (event) =>
		act(event, 'Pengaturan disimpan.', (client, form) =>
			supportAdminUpdateSettings({
				client,
				body: {
					payments_enabled: form.has('payments_enabled'),
					maintenance_mode: form.has('maintenance_mode'),
					order_deadline_hours: {
						diajukan: Number(form.get('diajukan')),
						ditawarkan: Number(form.get('ditawarkan')),
						menunggu_bayar: Number(form.get('menunggu_bayar'))
					},
					qris_fee_estimate_bps: whole(form, 'qris_fee_estimate_bps'),
					payout_bank_fee_estimate: whole(form, 'payout_bank_fee_estimate'),
					min_order_amount: whole(form, 'min_order_amount'),
					max_order_amount: whole(form, 'max_order_amount'),
					max_open_orders_per_buyer: whole(form, 'max_open_orders_per_buyer'),
					min_app_version: text(form, 'min_app_version') ?? '',
					holidays: (text(form, 'holidays') ?? '').split(/[\s,]+/).filter(Boolean)
				}
			})
		)
};
