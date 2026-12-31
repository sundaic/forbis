import {
	supportAdminAckAlert,
	supportAdminDashboard,
	supportAdminListAlerts
} from '#lib/api/index.js';
import { act } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const [counts, alerts] = await Promise.all([
		supportAdminDashboard({ client }),
		supportAdminListAlerts({ client, query: { acknowledged: false, per_page: 50 } })
	]);
	return { counts: unwrap(counts).data, alerts: unwrap(alerts).data };
};

export const actions: Actions = {
	ack: (event) =>
		act(event, 'Peringatan ditandai sudah dilihat.', (client, form) =>
			supportAdminAckAlert({ client, path: { alert_id: Number(form.get('alert_id')) } })
		)
};
