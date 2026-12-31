import { redirect } from '@sveltejs/kit';
import { supportCreateTicket, type TicketKind } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text } from '#lib/server/form.js';
import { attachment } from '#lib/server/tickets.js';
import type { Actions } from './$types';

export const actions: Actions = {
	default: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const { fileId, failure } = await attachment(client, form);
		if (failure) return failed(failure, form);
		const result = await supportCreateTicket({
			client,
			body: {
				kind: text(form, 'kind') as TicketKind,
				subject: text(form, 'subject') ?? '',
				message: text(form, 'message') ?? '',
				file_id: fileId
			}
		});
		if (result.error || !result.data) return failed(result, form);
		redirect(303, `/tiket/${result.data.data.id}`);
	}
};
