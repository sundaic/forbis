import { error } from '@sveltejs/kit';
import { financeFailPayout, financeListPayouts, financeSendPayout } from '#lib/api/index.js';
import type { Client } from '#lib/api/client/index.js';
import { formatRupiah } from '#lib/format.js';
import { listParams, numeric, review, uploadProof } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

const PER_PAGE = 100;

/** The API has no single-payout read, so look through the (newest first) list. */
async function findPayout(client: Client, id: number, url: URL) {
	// `?usaha=` narrows the search; action URLs lose it and scan everything.
	const business = listParams(url).int('usaha');
	for (let page = 1; ; page += 1) {
		const query = { page, per_page: PER_PAGE, business };
		const { data } = unwrap(await financeListPayouts({ client, query }));
		const found = data.find((payout) => payout.id === id);
		if (found) return found;
		if (data.length < PER_PAGE) error(404, 'Pencairan tidak ditemukan');
	}
}

export const load: PageServerLoad = async (event) => ({
	payout: await findPayout(apiClient(event), Number(event.params.id), event.url)
});

export const actions: Actions = {
	sent: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const path = { payout_id: Number(event.params.id) };
		if (!form.has('confirm')) {
			const payout = await findPayout(client, path.payout_id, event.url);
			const proof = await uploadProof(client, form, 'proof');
			if (proof.failure) return proof.failure;
			const to = payout.bank_snapshot;
			return review(
				'sent',
				'Tandai dana sudah terkirim ke penjual',
				[
					['Nominal', formatRupiah(payout.amount)],
					['Tujuan', `${to.bank_name} ${to.bank_account} a.n. ${to.bank_holder}`]
				],
				form,
				{ proof_file_id: proof.id }
			);
		}
		const result = await financeSendPayout({
			client,
			path,
			body: { proof_file_id: numeric(form, 'proof_file_id') }
		});
		if (result.error) return failed(result, form);
		return { success: 'Pencairan ditandai terkirim.' };
	},
	fail: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const path = { payout_id: Number(event.params.id) };
		const reason = text(form, 'reason') ?? '';
		if (!form.has('confirm')) {
			const payout = await findPayout(client, path.payout_id, event.url);
			return review(
				'fail',
				'Nyatakan transfer gagal dan kembalikan saldo',
				[
					['Saldo dikembalikan', formatRupiah(payout.amount + payout.bank_fee)],
					['Ke saldo', `Usaha #${payout.business_id}`],
					['Alasan', reason]
				],
				form
			);
		}
		const result = await financeFailPayout({ client, path, body: { reason } });
		if (result.error) return failed(result, form);
		return { success: 'Pencairan ditandai gagal, saldo sudah dikembalikan.' };
	}
};
