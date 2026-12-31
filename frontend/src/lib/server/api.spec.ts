import { afterEach, describe, expect, it, vi } from 'vitest';
import { catalogListCategories } from '#lib/api/index.js';
import { apiClient } from './api.js';
import { SESSION_COOKIE } from './session.js';

async function headersSentFor(cookie: string | undefined): Promise<Headers> {
	const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(Response.json({ data: [] })));
	vi.stubGlobal('fetch', fetchMock);
	const event = {
		cookies: { get: (name: string) => (name === SESSION_COOKIE ? cookie : undefined) },
		getClientAddress: () => '203.0.113.7'
	};
	await catalogListCategories({ client: apiClient(event as never) });
	return (fetchMock.mock.calls[0][0] as Request).headers;
}

describe('apiClient', () => {
	afterEach(() => vi.unstubAllGlobals());

	it("forwards the visitor's session and address", async () => {
		const headers = await headersSentFor('token-123');

		expect(headers.get('authorization')).toBe('Bearer token-123');
		expect(headers.get('x-client-ip')).toBe('203.0.113.7');
		expect(headers.get('x-client')).toBe('web');
	});

	it('sends no credentials for an anonymous visitor', async () => {
		expect((await headersSentFor(undefined)).has('authorization')).toBe(false);
	});

	it('reports an unreachable API as an error instead of throwing', async () => {
		vi.stubGlobal('fetch', () => Promise.reject(new TypeError('fetch failed')));
		const event = { cookies: { get: () => undefined }, getClientAddress: () => '127.0.0.1' };

		const result = await catalogListCategories({ client: apiClient(event as never) });

		expect(result.data).toBeUndefined();
		expect(result.error).toBeDefined();
	});
});
