import { adminGetAgreementVersion, adminUploadAgreementDocument } from '#lib/api/index.js';
import { act, routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { file, unwrap, upload } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await adminGetAgreementVersion({
		client: apiClient(event),
		path: { agreement_id: routeId(event.params.id) }
	});
	return { agreement: unwrap(result).data };
};

export const actions: Actions = {
	document: (event) =>
		act(event, 'Dokumen bermeterai disimpan.', async (client, form) => {
			const document = file(form, 'document');
			const uploaded = document && (await upload(client, document, 'bukti'));
			if (uploaded && !uploaded.data) return uploaded;
			return adminUploadAgreementDocument({
				client,
				path: {
					version_id: routeId(event.params.id),
					business_id: Number(form.get('business_id'))
				},
				// Without a file the API answers with the field error.
				body: { file_id: uploaded?.data?.data.file_id as number }
			});
		})
};
