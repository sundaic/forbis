import { catalogPublicConfig } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { readCart } from '#lib/server/cart.js';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async (event) => {
	const config = await catalogPublicConfig({ client: apiClient(event) });
	const user = event.locals.user;
	return {
		// Only what the chrome needs: no email or address in every page's data.
		user: user && {
			name: user.name,
			role: user.role,
			hasBusiness: Boolean(user.business)
		},
		cartCount: readCart(event.cookies).length,
		sandbox: config.data?.data.sandbox ?? false,
		maintenance: config.data?.data.maintenance ?? false
	};
};
