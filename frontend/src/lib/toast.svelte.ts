/** Messages shown over the page. Only ever filled in the browser, so nothing is shared on the server. */
export interface Toast {
	id: number;
	message: string;
	success: boolean;
}

const LIMIT = 3;
const SUCCESS_MS = 5_000;

export const toasts: Toast[] = $state([]);
let lastId = 0;

export function dismiss(id: number): void {
	const at = toasts.findIndex((item) => item.id === id);
	if (at >= 0) toasts.splice(at, 1);
}

/** An error is about the attempt that caused it: a new attempt or page starts clean. */
export function dismissErrors(): void {
	for (const item of toasts.filter((entry) => !entry.success)) dismiss(item.id);
}

/** Successes fade by themselves; problems stay until closed or the visitor moves on. */
export function toast(message: string, success = false): number {
	const same = toasts.find((item) => item.message === message);
	if (same) dismiss(same.id);
	const id = ++lastId;
	toasts.push({ id, message, success });
	if (toasts.length > LIMIT) toasts.shift();
	if (success) setTimeout(() => dismiss(id), SUCCESS_MS);
	return id;
}
