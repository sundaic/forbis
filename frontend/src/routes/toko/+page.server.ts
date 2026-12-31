import {
	catalogListMyProducts,
	financeMyBalance,
	mitraGetDashboard,
	mitraGetMyBusiness,
	orderListSales
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { status } = await event.parent();
	if (status === 'berakhir') return { overview: null };
	const client = apiClient(event);
	const [dashboard, business, balance, products, sales] = await Promise.all([
		mitraGetDashboard({ client }),
		mitraGetMyBusiness({ client }),
		financeMyBalance({ client }),
		catalogListMyProducts({ client, query: { status: 'aktif', per_page: 1 } }),
		orderListSales({ client, query: { per_page: 5 } })
	]);
	const recent = unwrap(sales);
	return {
		overview: {
			actions: unwrap(dashboard).data.actions,
			business: unwrap(business).data,
			balance: unwrap(balance).data.balance,
			activeProducts: unwrap(products).meta.total,
			orders: recent.data,
			orderCount: recent.meta.total
		}
	};
};
