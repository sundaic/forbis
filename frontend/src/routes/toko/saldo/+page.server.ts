import { financeMyBalance, financeMyLedger, financeMyPayouts } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const params = event.url.searchParams;
	const tab = params.get('tab') === 'pencairan' ? 'pencairan' : 'mutasi';
	const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1);
	const [balance, ledger, payouts] = await Promise.all([
		financeMyBalance({ client }),
		tab === 'mutasi' ? financeMyLedger({ client, query: { page } }) : null,
		tab === 'pencairan' ? financeMyPayouts({ client, query: { page } }) : null
	]);
	return {
		tab,
		balance: unwrap(balance).data,
		ledger: ledger && unwrap(ledger),
		payouts: payouts && unwrap(payouts)
	};
};
