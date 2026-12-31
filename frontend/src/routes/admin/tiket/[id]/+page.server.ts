import {
	supportAdminGetTicket,
	supportAdminReplyTicket,
	supportAdminUpdateTicket
} from '#lib/api/index.js';
import { act, routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { file, text, unwrap, upload } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await supportAdminGetTicket({
		client: apiClient(event),
		path: { ticket_id: routeId(event.params.id) }
	});
	return { ticket: unwrap(result).data };
};

const path = (params: { id: string }) => ({ ticket_id: routeId(params.id) });

export const actions: Actions = {
	reply: (event) =>
		act(event, 'Balasan terkirim.', async (client, form) => {
			const attachment = file(form, 'attachment');
			let file_id: number | undefined;
			if (attachment) {
				const uploaded = await upload(client, attachment, 'lampiran');
				if (!uploaded.data) return uploaded;
				file_id = uploaded.data.data.file_id;
			}
			return supportAdminReplyTicket({
				client,
				path: path(event.params),
				body: { body: text(form, 'body') ?? '', file_id }
			});
		}),
	status: (event) =>
		act(event, 'Status tiket disimpan.', (client, form) =>
			supportAdminUpdateTicket({
				client,
				path: path(event.params),
				body: {
					status: text(form, 'status') as 'diproses' | 'menunggu_pengguna' | 'selesai',
					note: text(form, 'note')
				}
			})
		)
};
