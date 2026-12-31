import type { ApplicationOut } from '#lib/api/index.js';

export const STEPS = [
	{ id: 'identitas', title: 'Identitas', note: 'identity', action: 'identity' },
	{ id: 'alumni', title: 'Alumni', note: 'alumni', action: 'alumni' },
	{ id: 'usaha', title: 'Usaha', note: 'business', action: 'business' },
	{ id: 'rekening', title: 'Rekening', note: 'bank', action: 'bank' },
	{ id: 'kirim', title: 'Kirim', note: null, action: 'submit' }
] as const;

export type StepId = (typeof STEPS)[number]['id'];

/** Which steps already hold everything the API requires before submitting. */
export function completed(application: ApplicationOut | null): Record<StepId, boolean> {
	const filled = (...values: unknown[]) => values.every((value) => value != null);
	const i = application?.identity;
	const a = application?.alumni;
	const b = application?.business;
	const bank = application?.bank;
	return {
		identitas:
			!!i &&
			filled(
				i.legal_name,
				i.nik_masked,
				i.birth_place,
				i.birth_date,
				i.address,
				i.ktp_file_id,
				i.selfie_file_id
			),
		alumni: !!a && filled(a.pesantren, a.batch_year, a.reference_name, a.reference_phone),
		usaha: !!b && filled(b.name, b.category_id, b.description, b.city, b.whatsapp),
		rekening: !!bank && filled(bank.bank_name, bank.bank_account, bank.bank_holder),
		kirim: false
	};
}
