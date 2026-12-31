import { error } from '@sveltejs/kit';
import { financeDisbursementProof } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

// Public proof of an infaq disbursement, shown in the page instead of downloaded.
export const GET: RequestHandler = async (event) => {
	const id = Number(event.params.id);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Bukti tidak ditemukan');
	const result = await financeDisbursementProof({
		client: apiClient(event),
		path: { disbursement_id: id },
		parseAs: 'stream'
	});
	if (!result.response?.ok) {
		const { status, message } = apiError(result);
		error(status, message);
	}
	const type = result.response.headers.get('content-type') ?? 'application/octet-stream';
	// Only what uploads are stored as is safe to render on this origin.
	const inline = type === 'image/webp' || type === 'application/pdf';
	const headers = new Headers({
		'Content-Type': type,
		'Content-Disposition': `${inline ? 'inline' : 'attachment'}; filename="penyaluran-${id}"`,
		'Cache-Control': 'public, max-age=3600'
	});
	const length = result.response.headers.get('content-length');
	if (length) headers.set('Content-Length', length);
	return new Response(result.response.body, { headers });
};
