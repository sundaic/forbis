import { redirect } from '@sveltejs/kit';
import {
	authLegalGet,
	catalogListCategories,
	mitraDeleteApplication,
	mitraGetApplication,
	mitraPutAlumni,
	mitraPutBank,
	mitraPutBusiness,
	mitraPutIdentity,
	mitraSubmitApplication
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError, failed, text, unwrap } from '#lib/server/form.js';
import { attach, int } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const [application, categories, terms, privacy] = await Promise.all([
		mitraGetApplication({ client }),
		catalogListCategories({ client }),
		authLegalGet({ client, path: { name: 'terms' } }),
		authLegalGet({ client, path: { name: 'privacy' } })
	]);
	// 404 means nothing has been saved yet.
	if (application.error && apiError(application).status !== 404) unwrap(application);
	return {
		application: application.data?.data ?? null,
		categories: unwrap(categories).data,
		versions: { terms: unwrap(terms).data.version, privacy: unwrap(privacy).data.version },
		isAdmin: event.locals.user?.role !== 'user',
		step: event.url.searchParams.get('langkah'),
		saved: event.url.searchParams.has('tersimpan'),
		deleted: event.url.searchParams.has('dihapus')
	};
};

const next = (step: string) => redirect(303, `/toko/daftar?langkah=${step}&tersimpan=1`);

export const actions: Actions = {
	identity: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		const broken =
			(await attach(client, form, 'ktp', 'ktp_file_id', 'ktp')) ??
			(await attach(client, form, 'selfie', 'selfie_file_id', 'selfie'));
		if (broken) return failed(broken, form);
		const result = await mitraPutIdentity({
			client,
			body: {
				legal_name: text(form, 'legal_name') ?? '',
				nik: text(form, 'nik') ?? '',
				birth_place: text(form, 'birth_place') ?? '',
				birth_date: text(form, 'birth_date') ?? '',
				address: text(form, 'address') ?? '',
				ktp_file_id: int(form, 'ktp_file_id'),
				selfie_file_id: int(form, 'selfie_file_id')
			}
		});
		if (result.error || !result.data) return failed(result, form);
		next('alumni');
	},
	alumni: async (event) => {
		const form = await event.request.formData();
		const result = await mitraPutAlumni({
			client: apiClient(event),
			body: {
				pesantren: text(form, 'pesantren') ?? '',
				batch_year: int(form, 'batch_year'),
				reference_name: text(form, 'reference_name') ?? '',
				reference_phone: text(form, 'reference_phone') ?? ''
			}
		});
		if (result.error || !result.data) return failed(result, form);
		next('usaha');
	},
	business: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		const broken = await attach(client, form, 'logo', 'logo_file_id', 'logo');
		if (broken) return failed(broken, form);
		const result = await mitraPutBusiness({
			client,
			body: {
				name: text(form, 'name') ?? '',
				category_id: int(form, 'category_id'),
				description: text(form, 'description') ?? '',
				city: text(form, 'city') ?? '',
				whatsapp: text(form, 'whatsapp') ?? '',
				nib: text(form, 'nib') ?? null,
				halal_cert_no: text(form, 'halal_cert_no') ?? null,
				logo_file_id: text(form, 'logo_file_id') ? int(form, 'logo_file_id') : null
			}
		});
		if (result.error || !result.data) return failed(result, form);
		next('rekening');
	},
	bank: async (event) => {
		const form = await event.request.formData();
		const result = await mitraPutBank({
			client: apiClient(event),
			body: {
				bank_name: text(form, 'bank_name') ?? '',
				bank_account: text(form, 'bank_account') ?? '',
				bank_holder: text(form, 'bank_holder') ?? ''
			}
		});
		if (result.error || !result.data) return failed(result, form);
		next('kirim');
	},
	submit: async (event) => {
		const form = await event.request.formData();
		const result = await mitraSubmitApplication({
			client: apiClient(event),
			body: {
				declarations: (form.get('declarations') === 'on') as true,
				terms_version: text(form, 'terms_version') ?? '',
				privacy_version: text(form, 'privacy_version') ?? ''
			}
		});
		if (result.error || !result.data) return failed(result, form);
		redirect(303, '/toko/daftar');
	},
	// Only drafts and rejected applications; the API refuses the rest and removes the uploads.
	delete: async (event) => {
		const result = await mitraDeleteApplication({ client: apiClient(event) });
		if (result.error) return failed(result);
		redirect(303, '/toko/daftar?dihapus=1');
	}
};
