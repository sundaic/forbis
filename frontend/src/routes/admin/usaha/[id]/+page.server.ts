import {
	adminApproveBusiness,
	adminCorrectBusiness,
	adminCorrectIdentity,
	adminCountersignAgreement,
	adminGetBusiness,
	adminGetIdentity,
	adminRejectBusiness,
	adminReviseBusiness,
	adminSuspendBusiness,
	adminTerminateBusiness,
	adminUnsuspendBusiness,
	adminVerifyHalal,
	adminVerifyNib,
	authMeOtp,
	catalogListCategories
} from '#lib/api/index.js';
import { act, routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const business_id = routeId(event.params.id);
	const client = apiClient(event);
	const [business, categories] = await Promise.all([
		adminGetBusiness({ client, path: { business_id } }),
		catalogListCategories({ client })
	]);
	return { business: unwrap(business).data, categories: unwrap(categories).data };
};

const path = (params: { id: string }) => ({ business_id: routeId(params.id) });
const reason = (form: FormData) => ({ reason: text(form, 'reason') ?? '' });
const STEPS = ['identity', 'alumni', 'business', 'bank'] as const;

export const actions: Actions = {
	identity: (event) =>
		act(event, 'Data identitas ditampilkan. Aksesmu tercatat di log audit.', (client) =>
			adminGetIdentity({ client, path: path(event.params) })
		),
	approve: (event) =>
		act(event, 'Pendaftaran disetujui. Mitra diminta menandatangani perjanjian.', (client, form) =>
			adminApproveBusiness({
				client,
				path: path(event.params),
				body: { alumni_verified: form.has('alumni_verified') }
			})
		),
	revise: (event) =>
		act(event, 'Catatan perbaikan dikirim ke mitra.', (client, form) =>
			adminReviseBusiness({
				client,
				path: path(event.params),
				body: {
					notes: Object.fromEntries(
						STEPS.flatMap((step) => {
							const note = text(form, step);
							return note ? [[step, note]] : [];
						})
					)
				}
			})
		),
	reject: (event) =>
		act(event, 'Pendaftaran ditolak.', (client, form) =>
			adminRejectBusiness({ client, path: path(event.params), body: reason(form) })
		),
	suspend: (event) =>
		act(event, 'Usaha ditangguhkan.', (client, form) =>
			adminSuspendBusiness({ client, path: path(event.params), body: reason(form) })
		),
	unsuspend: (event) =>
		act(event, 'Penangguhan dicabut.', (client, form) =>
			adminUnsuspendBusiness({ client, path: path(event.params), body: reason(form) })
		),
	terminate: (event) =>
		act(event, 'Pengakhiran kemitraan dimulai.', (client, form) =>
			adminTerminateBusiness({ client, path: path(event.params), body: reason(form) })
		),
	nib: (event) =>
		act(event, 'NIB ditandai terverifikasi.', (client) =>
			adminVerifyNib({ client, path: path(event.params) })
		),
	halal: (event) =>
		act(event, 'Status sertifikat halal disimpan.', (client, form) =>
			adminVerifyHalal({
				client,
				path: path(event.params),
				body: { verified: form.get('verified') === 'true', reason: text(form, 'reason') }
			})
		),
	otp: (event) =>
		act(event, 'Kode OTP dikirim ke email kamu.', (client) =>
			authMeOtp({ client, body: { purpose: 'agreement_sign' } })
		),
	countersign: (event) =>
		act(event, 'Perjanjian sudah ditandatangani atas nama Forbis.', (client, form) =>
			adminCountersignAgreement({
				client,
				path: path(event.params),
				body: {
					version_id: Number(form.get('version_id')),
					signed_name: text(form, 'signed_name') ?? '',
					otp_code: text(form, 'otp_code') ?? ''
				}
			})
		),
	correct: (event) =>
		act(event, 'Data usaha diperbarui.', (client, form) =>
			adminCorrectBusiness({
				client,
				path: path(event.params),
				body: {
					name: text(form, 'name'),
					description: text(form, 'description'),
					category_id: Number(form.get('category_id')) || undefined,
					...reason(form)
				}
			})
		),
	correctIdentity: (event) =>
		act(event, 'Data identitas diperbaiki.', (client, form) =>
			adminCorrectIdentity({
				client,
				path: path(event.params),
				body: {
					legal_name: text(form, 'legal_name'),
					nik: text(form, 'nik'),
					birth_place: text(form, 'birth_place'),
					birth_date: text(form, 'birth_date'),
					address: text(form, 'address'),
					...reason(form)
				}
			})
		)
};
