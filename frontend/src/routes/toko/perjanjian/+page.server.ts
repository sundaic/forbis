import { fail, redirect } from '@sveltejs/kit';
import {
	authMeOtp,
	mitraGetAgreement,
	mitraSignAgreement,
	type MitraSignAgreementData
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError, formValues, text, unwrap, type ApiResult } from '#lib/server/form.js';
import { int } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await mitraGetAgreement({ client: apiClient(event) });
	// 404: no agreement has been published yet.
	if (result.response?.status === 404) return { agreement: null, signedNow: false };
	return {
		agreement: unwrap(result).data,
		signedNow: event.url.searchParams.has('selesai')
	};
};

/** What the form shows again; `checked` because `values` keeps one string per name. */
function kept(form: FormData) {
	return { values: formValues(form), checked: form.getAll('checklist').map(String) };
}

function problem(result: ApiResult<unknown>, form: FormData, sent: boolean) {
	const { status, message, errors } = apiError(result);
	return fail(status, { sent, message, errors, ...kept(form) });
}

export const actions: Actions = {
	otp: async (event) => {
		const form = await event.request.formData();
		const result = await authMeOtp({
			client: apiClient(event),
			body: { purpose: 'agreement_sign' }
		});
		if (result.error || !result.data) return problem(result, form, false);
		return { sent: true, ...kept(form) };
	},
	sign: async (event) => {
		const form = await event.request.formData();
		const result = await mitraSignAgreement({
			client: apiClient(event),
			body: {
				version_id: int(form, 'version_id'),
				signed_name: text(form, 'signed_name') ?? '',
				checklist: form
					.getAll('checklist')
					.map(String) as MitraSignAgreementData['body']['checklist'],
				otp_code: text(form, 'code') ?? ''
			}
		});
		if (result.error || !result.data) return problem(result, form, true);
		redirect(303, '/toko/perjanjian?selesai=1');
	}
};
