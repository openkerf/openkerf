<script module lang="ts">
	/** How many dialogs are open, over every instance; the page asks it under the burn screen. */
	export const dialogs = $state({ open: 0 });

	/**
	 * Per window what had the focus when it opened, and behind that what its opener's own
	 * window came from. "Save" in the question about unsaved work opens *Save as…* and is
	 * gone by the time that window closes; then the focus goes to where the question came
	 * from.
	 */
	const openers = new WeakMap<Element, HTMLElement[]>();
	/** The last of those lists, for a window that opens when nothing has the focus. */
	let lastOpeners: HTMLElement[] = [];
</script>

<script lang="ts">
	import { untrack } from 'svelte';
	import { firstField, firstUsable, keepFocus } from '$lib/first-field';
	import { t } from '$lib/i18n/index.svelte';
	import Icon from './Icon.svelte';
	/**
	 * An overlay dialog for libraries and tools.
	 *
	 * By DESIGN-SYSTEM.md: the right-hand panel is for the here and now (selection,
	 * layers, machine, job); things you search and compare in get the room of a dialog of
	 * their own.
	 */
	let {
		title,
		open = $bindable(),
		size = 'm',
		steady = false,
		children,
		footer
	}: {
		title: string;
		open: boolean;
		/**
		 * How wide, by what the window holds: `s` a question, `m` a form, `l` a
		 * workspace, `xl` a workshop such as the library. Fourteen pixel widths came down
		 * to these four (`--dialog-*` in tokens.css).
		 */
		size?: 's' | 'm' | 'l' | 'xl';
		/** The same height whatever it shows: for a window with more than one view. */
		steady?: boolean;
		children: import('svelte').Snippet;
		/**
		 * The buttons that answer the question, if there are any.
		 *
		 * They stand here rather than at the end of the body: under a rule, outside the
		 * part that scrolls, so the answer is on screen however long the question is.
		 * The row itself is `.ask-actions` in `tokens.css` — the way out first, the
		 * answer that destroys in the middle, the primary last.
		 */
		footer?: import('svelte').Snippet;
	} = $props();

	let panel = $state<HTMLElement | null>(null);

	/**
	 * A flag on the root while any dialog is open, and how many are.
	 *
	 * The alarm about the machine sits above everything on purpose (AlarmCard: "an
	 * alarm belongs behind nothing"), and it is right about that — but it lay across
	 * the middle of the cut-path drawing, which is one picture and nothing else:
	 * measured 620 x 111 px over a drawing of 1006 x 522, hiding contour number 1.
	 * So the alarm stays on top and steps aside instead; it reads this flag.
	 */
	$effect(() => {
		if (!open) return;
		untrack(() => (dialogs.open += 1));
		document.documentElement.dataset.modal = 'open';
		return () => {
			dialogs.open = Math.max(0, untrack(() => dialogs.open) - 1);
			if (untrack(() => dialogs.open) === 0) {
				delete document.documentElement.dataset.modal;
			}
		};
	});

	/**
	 * Where the focus starts: the element that says `data-focus`, else the first field, else
	 * the first button. In a question that is the first of `.ask-actions`, the way out, so
	 * that Enter on a question nobody read changes nothing.
	 *
	 * It used to be the window itself, always. A field that asked for the focus lost it
	 * again: a click on the bed with the text tool and then typing left the field empty.
	 */
	function firstStop(): HTMLElement | null {
		return (
			firstField(panel) ??
			firstUsable(panel, ':scope > footer button') ??
			firstUsable(panel, ':scope > .body button')
		);
	}

	const anyStop = () => firstStop() ?? panel?.querySelector<HTMLElement>('.close') ?? panel;

	// And it stays inside for as long as the window is open: a view that changes takes the
	// pressed button away with it.
	$effect(() => {
		if (panel) return keepFocus(panel, anyStop);
	});

	/** What had the focus just before the window was there; its own field may take it at once. */
	let before: HTMLElement | null = null;
	$effect.pre(() => {
		if (open) before = document.activeElement as HTMLElement | null;
	});

	/**
	 * Focus goes in when the window opens and comes back out when it closes.
	 *
	 * Measured before this: Tab from an open cut-path window visited Close, Play and the
	 * scrubber and then walked out of the dialog into the page behind it (stop 4 of 10
	 * was already outside `[role=dialog]`), and Escape left `document.activeElement` on
	 * BODY — so the keyboard was back at the top of the page instead of at the button it
	 * came from. One fix here, for every dialog in the app.
	 */
	$effect(() => {
		if (!open) return;
		const from = before?.closest('[role="dialog"]');
		const back =
			before && before !== document.body
				? [before, ...((from && openers.get(from)) ?? [])]
				: lastOpeners;
		lastOpeners = back;
		if (panel) openers.set(panel, back);
		const window = panel;
		/** What this window gave the focus to itself, and may take it away from again. */
		let given: HTMLElement | null = null;
		const start = () => {
			const at = document.activeElement;
			if (window?.contains(at) && at !== window && at !== given) return true;
			const field = firstField(window);
			given = field ?? anyStop();
			given?.focus();
			return Boolean(field);
		};
		// What the window shows may still be on its way: the search field of a long list comes
		// with the list, and a button that is off while it reads drops the focus. The first
		// field gets it when it comes, unless somebody has pressed something by then.
		const arrives = new MutationObserver(() => start() && arrives.disconnect());
		const enough = () => arrives.disconnect();
		if (!start() && window) {
			arrives.observe(window, {
				childList: true,
				subtree: true,
				attributes: true,
				attributeFilter: ['disabled']
			});
			window.addEventListener('keydown', enough, { once: true });
			window.addEventListener('pointerdown', enough, { once: true });
		}
		return () => {
			enough();
			// Not when the focus is already somewhere else: a question that ends in another
			// window ("Save" on an unnamed project) has given it to that window.
			const at = document.activeElement;
			if (at && at !== document.body && !panel?.contains(at)) return;
			// The first that still takes it: gone, hidden and switched off all refuse. With
			// none left, the top bar is at least a place on the page.
			const top = [...document.querySelectorAll<HTMLElement>('header button')].filter(
				(button) => !button.closest('[role="dialog"]')
			);
			const rest = [...back, ...top];
			for (const one of rest) {
				one.focus();
				if (document.activeElement === one) return;
			}
		};
	});

	/** Everything inside the panel that can take focus, in document order. */
	function focusable(): HTMLElement[] {
		if (!panel) return [];
		return [
			...panel.querySelectorAll<HTMLElement>(
				'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), summary, [tabindex]:not([tabindex="-1"])'
			)
		].filter((node) => node.offsetParent !== null || node === document.activeElement);
	}

	function cycle(event: KeyboardEvent) {
		const stops = focusable();
		if (!stops.length) {
			// Nothing to move to: keep the ring on the panel rather than letting Tab out.
			event.preventDefault();
			panel?.focus();
			return;
		}
		const first = stops[0];
		const last = stops[stops.length - 1];
		const here = document.activeElement;
		if (event.shiftKey && (here === first || here === panel)) {
			event.preventDefault();
			last.focus();
		} else if (!event.shiftKey && here === last) {
			event.preventDefault();
			first.focus();
		} else if (!panel?.contains(here)) {
			event.preventDefault();
			first.focus();
		}
	}
</script>

<!-- For a focus outside the window, such as after dismissing the alarm that lies over it. -->
<svelte:window
	onkeydown={(e) => {
		if (open && e.key === 'Escape' && document.activeElement === document.body) open = false;
	}}
/>

{#if open}
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div
		class="backdrop"
		onclick={(e) => {
			if (e.target === e.currentTarget) open = false;
		}}
	>
		<!-- svelte-ignore a11y_no_noninteractive_element_to_interactive_role -->
		<section
			class="panel"
			class:steady
			style="width: min(var(--dialog-{size}), calc(100vw - 2 * var(--space-6)))"
			role="dialog"
			aria-modal="true"
			aria-label={title}
			tabindex="-1"
			bind:this={panel}
			onkeydown={(e) => {
				if (e.key === 'Escape') {
					e.stopPropagation();
					open = false;
				} else if (e.key === 'Tab') {
					cycle(e);
				}
			}}
		>
			<header>
				<h2 class="title">{title}</h2>
				<button
					class="btn ghost icon close"
					aria-label={t('common.close')}
					title={t('common.close')}
					onclick={() => (open = false)}><Icon name="close" /></button
				>
			</header>
			<div class="body">
				{@render children()}
			</div>
			{#if footer}
				<footer class="ask-actions">
					{@render footer()}
				</footer>
			{/if}
		</section>
	</div>
{/if}

<style>
	.backdrop {
		position: fixed;
		inset: 0;
		/* Above the notification stack (Message and ConnectionCard are both 60), below the
		   alarm (200) — an alarm about the machine outranks anything you are reading. It
		   was 20, and then the "No connection to the machine" card covered the top-left
		   490 x 130 px of the cut-path drawing and hid contour number 1 entirely
		   (measured, twice). Every other dialog holds text that reflows; this one is one
		   picture, and half a picture is a wrong picture. */
		z-index: var(--z-dialog);
		display: grid;
		place-items: center;
		padding: var(--space-6);
		/* v2: a dialog lies *in front of* the app, not in it. */
		background: var(--scrim);
	}
	.panel {
		display: flex;
		flex-direction: column;
		max-height: min(80vh, 760px);
		background: var(--surface-1);
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
		box-shadow: var(--lift-2);
		outline: none;
	}
	.steady { height: min(80vh, 760px); }
	.steady .body { flex: 1; }
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-3);
		padding: var(--space-3) var(--space-4);
		border-bottom: 1px solid var(--line);
	}
	.close {
		color: var(--text-2);
		margin-right: calc(-1 * var(--space-2));
	}
	.close:hover {
		color: var(--text-1);
	}
	.body {
		overflow-y: auto;
		padding: var(--space-4);
	}
	/* The layout is `.ask-actions` in tokens.css; what the window says for itself is
	   that the row is the foot of the window — a rule above it and the same padding as
	   the body beside it. */
	footer {
		flex: none;
		padding: var(--space-3) var(--space-4);
		border-top: 1px solid var(--line);
	}
</style>
