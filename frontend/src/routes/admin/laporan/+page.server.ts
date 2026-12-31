import {
	supportAdminListReports,
	supportAdminUpdateReport,
	type ReportStatus
} from '#lib/api/index.js';
import { act, oneOf, pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { url } = event;
	const result = await supportAdminListReports({
		client: apiClient(event),
		query: {
			status: oneOf(url, 'status', ['baru', 'ditindak', 'ditolak']),
			target_type: oneOf(url, 'target_type', ['product', 'business', 'user']),
			page: pageNumber(url)
		}
	});
	const { data, meta } = unwrap(result);
	return { reports: data, meta };
};

export const actions: Actions = {
	decide: (event) =>
		act(event, 'Laporan ditutup.', (client, form) =>
			supportAdminUpdateReport({
				client,
				path: { report_id: Number(form.get('report_id')) },
				body: { status: text(form, 'status') as ReportStatus, note: text(form, 'note') }
			})
		)
};
