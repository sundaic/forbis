import type { MeOut } from '#lib/api/index.js';

declare global {
	namespace App {
		interface Locals {
			/** The signed-in account, resolved once per request in hooks.server.ts. */
			user: MeOut | null;
		}
	}
}

export {};
