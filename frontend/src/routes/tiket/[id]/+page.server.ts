import { error } from '@sveltejs/kit';
import { supportGetTicket, supportPostTicketMessage } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import { attachment } from '#lib/server/tickets.js';
import type { Actions, PageServerLoad } from './$types';

function ticketId(value: string): number {
	const id = Number(value);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Tiket tidak ditemukan');
	return id;
}

export const load: PageServerLoad = async (event) => {
	const path = { ticket_id: ticketId(event.params.id) };
	const result = await supportGetTicket({ client: apiClient(event), path });
	return { ticket: unwrap(result).data };
};

export const actions: Actions = {
	default: async (event) => {
		const path = { ticket_id: ticketId(event.params.id) };
		const form = await event.request.formData();
		const client = apiClient(event);
		const { fileId, failure } = await attachment(client, form);
		if (failure) return failed(failure, form);
		const result = await supportPostTicketMessage({
			client,
			path,
			body: { body: text(form, 'body') ?? '', file_id: fileId }
		});
		if (result.error) return failed(result, form);
		return { sent: true };
	}
};
