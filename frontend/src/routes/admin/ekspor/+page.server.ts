import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

// Nothing is read here, so no API call would refuse the other roles.
export const load: PageServerLoad = ({ locals }) => {
	const role = locals.user?.role;
	if (role !== 'keuangan' && role !== 'superadmin') error(403, 'Kamu tidak punya akses');
};
