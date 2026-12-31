import { redirect } from '@sveltejs/kit';
import { authLogout } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import { clearSession } from '#lib/server/session.js';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = async (event) => {
	const result = await authLogout({ client: apiClient(event) });
	// This browser is signed out either way; a session the API kept expires on its own.
	if (result.error && result.response?.status !== 401) {
		console.error('logout failed', apiError(result).code);
	}
	clearSession(event.cookies);
	redirect(303, '/');
};

export const GET: RequestHandler = () => redirect(303, '/');
