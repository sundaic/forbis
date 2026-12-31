import {
	financeGetRefund,
	financeProcessRefund,
	financeReopenRefund,
	financeSendRefund
} from '#lib/api/index.js';
import { formatRupiah } from '#lib/format.js';
import { numeric, review, rupiah, uploadProof } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const path = { refund_id: Number(event.params.id) };
	return { refund: unwrap(await financeGetRefund({ client: apiClient(event), path })).data };
};

export const actions: Actions = {
	process: async (event) => {
		const result = await financeProcessRefund({
			client: apiClient(event),
			path: { refund_id: Number(event.params.id) }
		});
		if (result.error) return failed(result);
		return { success: 'Refund diambil untuk kamu proses. Silakan transfer.' };
	},
	reopen: async (event) => {
		const form = await event.request.formData();
		const result = await financeReopenRefund({
			client: apiClient(event),
			path: { refund_id: Number(event.params.id) },
			body: { reason: text(form, 'reason') ?? '' }
		});
		if (result.error) return failed(result, form);
		return { success: 'Pembeli diminta memperbaiki data rekening.' };
	},
	sent: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const path = { refund_id: Number(event.params.id) };
		if (!form.has('confirm')) {
			const { data } = await financeGetRefund({ client, path });
			const proof = await uploadProof(client, form, 'proof');
			if (proof.failure) return proof.failure;
			const to = data?.data.destination;
			return review(
				'sent',
				'Tandai dana refund sudah terkirim',
				[
					['Nominal', data ? formatRupiah(data.data.amount) : '-'],
					['Biaya transfer', rupiah(form, 'bank_fee')],
					['Tujuan', to ? `${to.bank_name} ${to.account_number} a.n. ${to.account_holder}` : '-']
				],
				form,
				{ proof_file_id: proof.id }
			);
		}
		const result = await financeSendRefund({
			client,
			path,
			body: {
				bank_fee: numeric(form, 'bank_fee'),
				proof_file_id: numeric(form, 'proof_file_id')
			}
		});
		if (result.error) return failed(result, form);
		return { success: 'Refund ditandai terkirim.' };
	}
};
