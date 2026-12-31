import {
	Banknote,
	BookOpen,
	ClipboardList,
	CreditCard,
	Download,
	FileSignature,
	Flag,
	HandCoins,
	LayoutDashboard,
	LifeBuoy,
	MessageSquareWarning,
	Package,
	ReceiptText,
	RotateCcw,
	Scale,
	ScrollText,
	Settings,
	SquarePen,
	Store,
	Tags,
	Users,
	Webhook
} from '@lucide/svelte';
import type { Role } from '#lib/api/index.js';

const ALL: Role[] = ['verifikator', 'keuangan', 'superadmin'];
const VERIFY: Role[] = ['verifikator', 'superadmin'];
const FINANCE: Role[] = ['keuangan', 'superadmin'];
const SUPER: Role[] = ['superadmin'];

/** Follows the "Area admin" table in docs/api.md. The API enforces it; this only hides. */
const ITEMS = [
	{ href: '/admin', label: 'Dasbor', icon: LayoutDashboard, roles: ALL },
	{ href: '/admin/usaha', label: 'Usaha', icon: Store, roles: VERIFY },
	{ href: '/admin/produk', label: 'Produk', icon: Package, roles: VERIFY },
	{ href: '/admin/kategori', label: 'Kategori', icon: Tags, roles: VERIFY },
	{ href: '/admin/laporan', label: 'Laporan', icon: Flag, roles: VERIFY },
	{ href: '/admin/tiket', label: 'Tiket', icon: LifeBuoy, roles: VERIFY },
	{ href: '/admin/komplain', label: 'Komplain', icon: MessageSquareWarning, roles: VERIFY },
	{ href: '/admin/pesanan', label: 'Pesanan', icon: ClipboardList, roles: ALL },
	{ href: '/admin/pembayaran', label: 'Pembayaran', icon: CreditCard, roles: FINANCE },
	{ href: '/admin/bukti-bayar', label: 'Bukti bayar', icon: ReceiptText, roles: FINANCE },
	{ href: '/admin/webhook', label: 'Webhook', icon: Webhook, roles: FINANCE },
	{ href: '/admin/refund', label: 'Refund', icon: RotateCcw, roles: FINANCE },
	{ href: '/admin/pencairan', label: 'Pencairan', icon: Banknote, roles: FINANCE },
	{ href: '/admin/infaq', label: 'Infaq', icon: HandCoins, roles: FINANCE },
	{ href: '/admin/rekonsiliasi', label: 'Rekonsiliasi', icon: Scale, roles: FINANCE },
	{ href: '/admin/ledger', label: 'Ledger', icon: BookOpen, roles: FINANCE },
	{ href: '/admin/koreksi', label: 'Koreksi', icon: SquarePen, roles: FINANCE },
	{ href: '/admin/ekspor', label: 'Ekspor', icon: Download, roles: FINANCE },
	{ href: '/admin/pengguna', label: 'Pengguna', icon: Users, roles: SUPER },
	{ href: '/admin/perjanjian', label: 'Perjanjian', icon: FileSignature, roles: SUPER },
	{ href: '/admin/pengaturan', label: 'Pengaturan', icon: Settings, roles: SUPER },
	{ href: '/admin/audit', label: 'Audit', icon: ScrollText, roles: SUPER }
];

export const adminNav = (role: string | undefined) =>
	ITEMS.filter((item) => (item.roles as string[]).includes(role ?? ''));
