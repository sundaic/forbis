const rupiahFormat = new Intl.NumberFormat('id-ID', {
	style: 'currency',
	currency: 'IDR',
	maximumFractionDigits: 0
});

const wibFormat = new Intl.DateTimeFormat('id-ID', {
	dateStyle: 'long',
	timeStyle: 'short',
	timeZone: 'Asia/Jakarta'
});

export const formatRupiah = (amount: number): string => rupiahFormat.format(amount);

/** Always Jakarta time and labelled, whatever the visitor's device is set to. */
export const formatWib = (iso: string): string => `${wibFormat.format(new Date(iso))} WIB`;
