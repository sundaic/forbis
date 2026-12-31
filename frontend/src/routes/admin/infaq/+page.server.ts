import {
	financeCreateDisbursement,
	financeInfaqSummary,
	financeListDisbursements
} from '#lib/api/index.js';
import { listParams, numeric, review, rupiah, uploadProof } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const [summary, list] = await Promise.all([
		financeInfaqSummary({ client, query: { per_page: 1 } }),
		financeListDisbursements({ client, query: listParams(event.url).period })
	]);
	return { summary: unwrap(summary).data, list: unwrap(list) };
};

export const actions: Actions = {
	disburse: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		if (!form.has('confirm')) {
			const proof = await uploadProof(client, form, 'proof');
			if (proof.failure) return proof.failure;
			const redacted = await uploadProof(client, form, 'public_proof');
			if (redacted.failure) return redacted.failure;
			return review(
				'disburse',
				'Catat penyaluran infaq',
				[
					['Penerima', text(form, 'recipient') ?? '-'],
					['Nominal', rupiah(form, 'amount')],
					['Biaya transfer', rupiah(form, 'bank_fee')],
					['Catatan publik', text(form, 'note') ?? '-']
				],
				form,
				{ proof_file_id: proof.id, public_proof_file_id: redacted.id }
			);
		}
		const result = await financeCreateDisbursement({
			client,
			body: {
				recipient: text(form, 'recipient') ?? '',
				amount: numeric(form, 'amount'),
				bank_fee: numeric(form, 'bank_fee'),
				proof_file_id: numeric(form, 'proof_file_id'),
				public_proof_file_id: numeric(form, 'public_proof_file_id'),
				note: text(form, 'note') ?? null
			}
		});
		if (result.error) return failed(result, form);
		return { success: 'Penyaluran infaq tercatat.' };
	}
};
