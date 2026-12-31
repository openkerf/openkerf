/**
 * One source for "what kind of screen am I on, and what does that mean".
 *
 * Gap J9: where an action lived differed per screen, and that agreement was in
 * two places. JobControls hid its own start/pause/stop with
 * `@media (max-width: 1199px)`; TopBar showed its own on a JS prop `tablet` the
 * page worked out. Two numbers for one rule — and therefore two places that can
 * drift, with the worst outcome being that the pause button sits nowhere at one
 * width, or twice.
 *
 * The bounds are here once, and beside them the *rules* that follow from them.
 * Components would rather read `screen.controlsInBar` than `screen.tablet`: a rule
 * with a name explains why it exists, a width does not.
 */

/** Up to here it is a tablet; above it a desk with a mouse. */
export const TABLET_MAX = 1199;

function matches(query: string): boolean {
	if (typeof window === 'undefined' || !window.matchMedia) return false;
	return window.matchMedia(query).matches;
}

/** A screen under a finger, of any width: an iPad of 1366 px is a tablet too. */
const TOUCH = '(hover: none) and (pointer: coarse)';
const TABLET = `(max-width: ${TABLET_MAX}px)`;
const UPRIGHT = `${TABLET} and (orientation: portrait)`;

class Screen {
	tablet = $state(matches(TABLET));
	/** Held upright: the panel lies under the bed and not beside it. */
	panelBelow = $state(matches(UPRIGHT));

	get desktop() {
		return !this.tablet;
	}

	/**
	 * Do start, pause and stop live in the top bar?
	 *
	 * On a tablet they do: the right-hand panel can be collapsed and the status bar
	 * does not fit buttons at 768. The top bar never folds shut, so that is where
	 * the controls stay put. On the desktop they are in the Job panel, where the
	 * preflight is too.
	 */
	get controlsInBar() {
		return this.tablet;
	}

	/** The other way round, with a name of its own so the reader need not negate. */
	get controlsInPanel() {
		return this.desktop;
	}

	/**
	 * Is there no pointer that can hover here?
	 *
	 * A `title` is the app's usual place for the reason a button is dead, and on a
	 * touch screen there is no way to read one. Where that reason is the difference
	 * between "this is broken" and "select two shapes first", it has to be on the
	 * screen instead — see the print-and-cut block in `JobControls`. Bound to the same
	 * width as the rule above rather than to `pointer: coarse`, so that one number
	 * still decides what a tablet is; a trackpad at 1100 px gets a line it did not need,
	 * which costs less than a tablet getting no reason at all.
	 */
	get noHover() {
		return this.tablet;
	}

	/** Does this screen stand beside the laser? Then a job that begins takes it (`burn.svelte.ts`). */
	get besideLaser() {
		return this.tablet || matches(TOUCH);
	}

	/** Follow along; returns a cleanup function. Call it inside an `$effect`. */
	follow(): () => void {
		if (typeof window === 'undefined' || !window.matchMedia) return () => {};
		const tablet = window.matchMedia(TABLET);
		const upright = window.matchMedia(UPRIGHT);
		const update = () => {
			this.tablet = tablet.matches;
			this.panelBelow = upright.matches;
		};
		update();
		tablet.addEventListener('change', update);
		upright.addEventListener('change', update);
		return () => {
			tablet.removeEventListener('change', update);
			upright.removeEventListener('change', update);
		};
	}
}

export const screen = new Screen();
