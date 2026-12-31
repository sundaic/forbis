import { fail, redirect } from '@sveltejs/kit';
import {
	authMeOtp,
	catalogListCategories,
	mitraChangeBank,
	mitraCloseBusiness,
	mitraGetBankHistory,
	mitraGetMyBusiness,
	mitraUpdateMyBusiness
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError, formValues, text, unwrap, type ApiResult } from '#lib/server/form.js';
import { attach, int } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const [business, categories, history] = await Promise.all([
		mitraGetMyBusiness({ client }),
		catalogListCategories({ client }),
		mitraGetBankHistory({ client, query: { per_page: 10 } })
	]);
	return {
		business: unwrap(business).data,
		categories: unwrap(categories).data,
		history: unwrap(history).data
	};
};

type Section = 'open' | 'profile' | 'bank' | 'close';

/** The page has several forms, so every outcome says which one it belongs to. */
function outcome(section: Section, result: ApiResult<unknown>, success: string, form?: FormData) {
	if (!result.error && result.data) return { section, success };
	const { status, message, errors } = apiError(result);
	return fail(status, { section, message, errors, values: form ? formValues(form) : {} });
}

export const actions: Actions = {
	open: async (event) => {
		const form = await event.request.formData();
		const is_open = form.get('is_open') === 'true';
		const result = await mitraUpdateMyBusiness({ client: apiClient(event), body: { is_open } });
		return outcome('open', result, is_open ? 'Toko dibuka.' : 'Toko ditutup sementara.');
	},
	profile: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		const previousLogo = text(form, 'logo_file_id');
		const broken = await attach(client, form, 'logo', 'logo_file_id', 'logo');
		if (broken) return outcome('profile', broken, '', form);
		const logo = text(form, 'logo_file_id');
		const result = await mitraUpdateMyBusiness({
			client,
			body: {
				name: text(form, 'name') ?? '',
				category_id: int(form, 'category_id'),
				description: text(form, 'description') ?? '',
				city: text(form, 'city') ?? '',
				whatsapp: text(form, 'whatsapp') ?? '',
				service_area: text(form, 'service_area') ?? null,
				open_hours: text(form, 'open_hours') ?? null,
				nib: text(form, 'nib') ?? null,
				halal_cert_no: text(form, 'halal_cert_no') ?? null,
				...(logo !== previousLogo && { logo_file_id: int(form, 'logo_file_id') })
			}
		});
		return outcome('profile', result, 'Profil toko disimpan.', form);
	},
	otp: async (event) => {
		const form = await event.request.formData();
		const result = await authMeOtp({ client: apiClient(event), body: { purpose: 'bank_change' } });
		if (result.error || !result.data) return outcome('bank', result, '', form);
		return {
			section: 'bank' as const,
			success: 'Kode sudah dikirim ke emailmu.',
			values: formValues(form)
		};
	},
	bank: async (event) => {
		const form = await event.request.formData();
		const result = await mitraChangeBank({
			client: apiClient(event),
			body: {
				bank_name: text(form, 'bank_name') ?? '',
				bank_account: text(form, 'bank_account') ?? '',
				bank_holder: text(form, 'bank_holder') ?? '',
				otp_code: text(form, 'code') ?? ''
			}
		});
		return outcome(
			'bank',
			result,
			'Rekening diganti. Pencairan ditahan 72 jam demi keamanan.',
			form
		);
	},
	close: async (event) => {
		const result = await mitraCloseBusiness({ client: apiClient(event) });
		if (result.error || !result.data) return outcome('close', result, '');
		redirect(303, '/toko');
	}
};
