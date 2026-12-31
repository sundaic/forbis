import { requestCode, signInLoad, verifyCode } from '#lib/server/account.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => ({
	...(await signInLoad(event)),
	email: event.url.searchParams.get('email') ?? ''
});

export const actions: Actions = {
	request: (event) => requestCode(event, true),
	verify: verifyCode
};
