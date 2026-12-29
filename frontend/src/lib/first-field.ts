/**
 * The first thing inside a window or a page that wants typing: `data-focus`, or else the
 * first field. A tick box or a slider is a setting among others, and does not count.
 */
const FIELD =
	'input:not([type="checkbox"], [type="radio"], [type="range"], [type="file"]), select, textarea';

/** The first of these that can take the focus now. */
export function firstUsable(root: HTMLElement | null, selector: string): HTMLElement | null {
	return (
		[...(root?.querySelectorAll<HTMLElement>(selector) ?? [])].find(
			(node) => !node.matches(':disabled') && node.checkVisibility()
		) ?? null
	);
}

export const firstField = (root: HTMLElement | null) =>
	firstUsable(root, '[data-focus]') ?? firstUsable(root, FIELD);

const usable = (node: HTMLElement) =>
	node.isConnected && !node.matches(':disabled') && node.checkVisibility();

/**
 * Keeps the focus inside `root` when the control that had it goes away.
 *
 * Measured without it: Enter on a first material, or "Alignment done" on a photo, left the
 * focus on BODY. Escape then did nothing, and Backspace deleted the shape behind the window.
 *
 * A control that is only off for a moment (a button that saves) gets the focus back when it
 * is on again; until then `root` holds it. One that is gone gives it to `stop`. Somebody who
 * pressed somewhere else keeps what they pressed.
 */
export function keepFocus(root: HTMLElement, stop: () => HTMLElement | null): () => void {
	let last: HTMLElement | null = null;
	let waiting: HTMLElement | null = null;

	function look() {
		const at = document.activeElement;
		if (waiting) {
			const node = waiting;
			if (at !== root) waiting = null;
			else if (usable(node)) node.focus();
			else if (!node.isConnected || !node.checkVisibility()) {
				waiting = null;
				(stop() ?? root).focus();
			}
			return;
		}
		if (!last) return;
		if (usable(last) || (at && at !== document.body && at !== last)) {
			if (at !== last) last = null;
			return;
		}
		if (last.isConnected && last.checkVisibility()) {
			waiting = last;
			root.focus();
		} else (stop() ?? root).focus();
	}
	function into(event: FocusEvent) {
		if (event.target === root) return;
		last = event.target as HTMLElement;
		waiting = null;
	}
	// Whether it was left or taken away only shows once whatever is happening has happened.
	const out = () => queueMicrotask(look);

	const watch = new MutationObserver(look);
	watch.observe(root, {
		childList: true,
		subtree: true,
		attributes: true,
		attributeFilter: ['disabled', 'hidden', 'open']
	});
	root.addEventListener('focusin', into);
	root.addEventListener('focusout', out);
	if (root.contains(document.activeElement) && document.activeElement !== root)
		last = document.activeElement as HTMLElement;
	return () => {
		watch.disconnect();
		root.removeEventListener('focusin', into);
		root.removeEventListener('focusout', out);
	};
}
