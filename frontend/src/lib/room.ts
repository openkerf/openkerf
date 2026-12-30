/**
 * Fixed cards that hang under each other have to know each other's height.
 *
 * The card at the top passes its own on in a variable on `:root`, with the gap in it; the
 * next one adds that to its `top`. Gone with the card.
 */
export function passHeight(card: HTMLElement, name: string): () => void {
	const root = document.documentElement;
	const measure = () =>
		root.style.setProperty(name, `calc(${Math.ceil(card.offsetHeight)}px + var(--space-2))`);
	measure();
	// The height changes with the text and with the width of the window.
	const watch = new ResizeObserver(measure);
	watch.observe(card);
	return () => {
		watch.disconnect();
		root.style.removeProperty(name);
	};
}
