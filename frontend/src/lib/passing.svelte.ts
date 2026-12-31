/** How long a message stays that only says something went well. */
const LONG_ENOUGH = 8000;

/**
 * Lets such a message go by itself; call it once, while a component is made.
 *
 * Not while somebody points at it or has walked into it with the keyboard. A question, a
 * warning and a refusal do not belong here: those stay until they are answered.
 */
export function passes(shown: () => unknown, clear: () => void) {
	$effect(() => {
		if (!shown()) return;
		let timer = setTimeout(function look() {
			if (document.querySelector('.notices :is(:hover, :focus-visible)'))
				timer = setTimeout(look, 1000);
			else clear();
		}, LONG_ENOUGH);
		return () => clearTimeout(timer);
	});
}
