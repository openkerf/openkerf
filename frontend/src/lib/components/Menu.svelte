<script lang="ts">
	/**
	 * The context menu — one component for all the places one hangs: on a shape,
	 * on the canvas, and on a row in a list.
	 *
	 * Why one component and not three: the contents differ per place, the
	 * behaviour must not. A menu that closes with Escape here but not there, or
	 * that takes arrow keys in one spot and not the next, costs more than it
	 * gives. What is right here once is right everywhere.
	 *
	 * What it does, and why:
	 * - **Opens at the cursor**, and flips as soon as it meets an edge. A menu
	 *   hanging half outside the window is a menu whose lower half you cannot
	 *   choose.
	 * - **Fully keyboard driven**: arrows walk the choosable rows and skip the
	 *   disabled ones (a tab stop on something that cannot be done is a detour),
	 *   Enter chooses, Escape closes, Home/End jump. Submenus open with → and
	 *   close with ←. The focus itself is on the row you are at, so a screen reader
	 *   says the row and the ring is the one the rest of the app has.
	 * - **Gives the focus back** to what opened it, also when something is chosen: a
	 *   menu that takes the focus away with it leaves the next Tab at the top of the
	 *   page.
	 * - **Disabled rows stay put**, with the reason in the tooltip. Removing them
	 *   would mean the menu changes shape per selection, and then there is no
	 *   place left to learn where something is.
	 * - **The shortcut is right-aligned** in its own column, because that is where
	 *   you learn it: not from a manual but from the menu.
	 */
	import { tick, untrack } from 'svelte';
	import ArrangeIcon from './ArrangeIcon.svelte';
	import Icon from './Icon.svelte';
	import type { Menu, MenuItem } from '$lib/actions';

	let {
		menu,
		label,
		x,
		y,
		upward = false,
		icons = false,
		onClose
	}: {
		menu: Menu;
		/** What it is a menu of. Heard and not seen: on screen the place says it. */
		label: string;
		/** Position in screen coordinates; the menu finds its own fitting corner. */
		x: number;
		y: number;
		/** For a menu hanging off a button near the bottom: `y` is then the
		 *  *bottom* edge of the menu instead of the top. A flyout that lands on top
		 *  of its own button covers what you just pointed at. */
		upward?: boolean;
		/** The picture of each row before its name, where the pictures are what tells them apart. */
		icons?: boolean;
		onClose: () => void;
	} = $props();

	let box = $state<HTMLElement | null>(null);
	/**
	 * What had the focus when this menu opened, so that closing can give it back.
	 *
	 * Measured without it, in the Series window and in the material library alike:
	 * Escape closed the menu and left `document.activeElement` on BODY — outside the
	 * dialog. The dialog's own Escape and its Tab trap both hang off a keydown on its
	 * panel, so from there Escape no longer closed the window and Tab walked through
	 * the page behind it. And when a row is chosen it goes back *before* the action runs,
	 * so an action that opens a window or a field takes it from there, and one that does
	 * not leaves the reader where they were.
	 */
	const opener = typeof document === 'undefined' ? null : (document.activeElement as HTMLElement | null);
	let width = $state(240);
	let height = $state(320);
	let viewport = $state({ w: 1440, h: 900 });

	// Flip rather than clip. Measured with the canvas menu at bottom right:
	// without this, 180px fell outside the viewport and the bottom four rows were
	// unreachable.
	let place = $derived({
		left: x + width + 8 > viewport.w ? Math.max(4, x - width) : x,
		top: upward
			? Math.max(4, y - height)
			: y + height + 8 > viewport.h
				? Math.max(4, viewport.h - height - 8)
				: y
	});

	/** A column for the ticks only in a menu that has any: in the project menu every name stood
	 *  24 px in for nothing. */
	let ticks = $derived(
		menu.some((group) => group.items.some((item) => item !== 'separator' && item.on !== undefined))
	);
	/** Only the rows you can land on. */
	let choosable = $derived(
		menu.flatMap((groep) =>
			groep.items.filter((item): item is MenuItem => item !== 'separator' && !item.off)
		)
	);
	let cursor = $state(-1);
	let openSub = $state<string | null>(null);
	/** Where the keys are in the open submenu, over its choosable rows; -1 is outside it. */
	let subCursor = $state(-1);
	let children = $derived.by(() => {
		const parent = choosable.find((item) => item.id === openSub);
		return parent && 'items' in parent ? parent.items.filter((child) => !child.off) : [];
	});

	function choose(item: MenuItem) {
		if (item.off) return;
		if ('items' in item) {
			// Not a switch: the pointer opened it by arriving, and on a touch screen arriving
			// and pressing are one tap.
			openSub = item.id;
			subCursor = -1;
			return;
		}
		dismiss();
		item.run();
	}

	/** Close, and hand the focus back to where it came from. */
	function dismiss() {
		onClose();
		opener?.focus?.({ preventScroll: true });
	}

	/**
	 * The right button beside the menu: this one goes, and what lies there may open its
	 * own. The press itself lands on the layer under the menu, so it is handed on.
	 */
	async function pressedElsewhere(event: MouseEvent) {
		event.preventDefault();
		dismiss();
		await tick();
		const { clientX, clientY } = event;
		document
			.elementFromPoint(clientX, clientY)
			?.dispatchEvent(
				new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX, clientY })
			);
	}

	function step(direction: number) {
		if (!choosable.length) return;
		cursor =
			cursor < 0 && direction < 0
				? choosable.length - 1
				: (cursor + direction + choosable.length) % choosable.length;
		openSub = null;
		subCursor = -1;
	}

	/** A submenu beside its row: on the right, or on the left without room, and on screen. */
	function beside(node: HTMLElement) {
		const row = node.parentElement!.getBoundingClientRect();
		const { width: w, height: h } = node.getBoundingClientRect();
		const left = row.right + w > viewport.w ? row.left - w : row.right;
		node.style.left = `${Math.max(0, left)}px`;
		node.style.top = `${Math.max(0, Math.min(row.top, viewport.h - h))}px`;
	}

	/** The keys inside a submenu. A block of icons is walked in both directions. */
	function onSubKey(key: string, grid: boolean) {
		const count = children.length;
		if (key === 'ArrowLeft' && (!grid || subCursor === 0)) {
			openSub = null;
			subCursor = -1;
		} else if (key === 'ArrowDown' || (grid && key === 'ArrowRight')) subCursor = (subCursor + 1) % count;
		else if (key === 'ArrowUp' || (grid && key === 'ArrowLeft'))
			subCursor = (subCursor - 1 + count) % count;
		else if (key === 'Home') subCursor = 0;
		else if (key === 'End') subCursor = count - 1;
		else if (key === 'Enter' || key === ' ') choose(children[subCursor]);
	}

	function onKey(event: KeyboardEvent) {
		// The rows are no stops of their own: Tab goes on from where the menu hangs.
		if (event.key === 'Tab') return dismiss();
		const keys = ['ArrowDown', 'ArrowUp', 'Home', 'End', 'Enter', ' ', 'Escape', 'ArrowRight', 'ArrowLeft'];
		if (!keys.includes(event.key)) return;
		event.preventDefault();
		event.stopPropagation();
		if (event.key === 'Escape') return dismiss();
		const parent = choosable[cursor];
		if (subCursor >= 0 && parent && 'items' in parent)
			return onSubKey(event.key, Boolean(parent.grid));
		if (event.key === 'ArrowDown') return step(1);
		if (event.key === 'ArrowUp') return step(-1);
		if (event.key === 'Home') return (cursor = 0);
		if (event.key === 'End') return (cursor = choosable.length - 1);
		const current = choosable[cursor];
		if (!current) return;
		if ('items' in current && event.key !== 'ArrowLeft') {
			openSub = current.id;
			subCursor = children.length ? 0 : -1;
			return;
		}
		if (event.key === 'ArrowLeft') {
			openSub = null;
			return;
		}
		if (event.key === 'ArrowRight') return;
		choose(current);
	}

	// Opened by keyboard it starts on its first row. Opened with the pointer nothing is
	// marked until the pointer or a key says where.
	const byKeyboard = opener?.matches?.(':focus-visible') ?? false;
	$effect(() => {
		box?.focus({ preventScroll: true });
		untrack(() => {
			if (byKeyboard && choosable.length) cursor = 0;
		});
	});
	// The arrows walk a scrolling menu too: the row they land on comes into view.
	$effect(() => {
		if (cursor < 0 || !box) return;
		const at =
			subCursor < 0
				? box.querySelector<HTMLElement>(`[data-row="${cursor}"]`)
				: box.querySelector<HTMLElement>(`.submenu [data-at="${subCursor}"]`);
		at?.focus({ preventScroll: true });
		at?.scrollIntoView({ block: 'nearest' });
	});
</script>

<svelte:window bind:innerWidth={viewport.w} bind:innerHeight={viewport.h} />

<!-- Clicking outside closes it. Its own layer underneath, because a document
     listener would also catch the very click that opened the menu. On the click and
     not on the press: closed on the press, the rest of it went on to what lies below
     and took the focus from the window the menu is in. -->
<!-- svelte-ignore a11y_click_events_have_key_events -->
<div
	class="backdrop"
	role="presentation"
	onmousedown={(e) => e.preventDefault()}
	onclick={dismiss}
	oncontextmenu={pressedElsewhere}
></div>

<div
	class="menu"
	role="menu"
	aria-label={label}
	tabindex="-1"
	bind:this={box}
	bind:clientWidth={width}
	bind:clientHeight={height}
	style="left: {place.left}px; top: {place.top}px"
	onkeydown={onKey}
	oncontextmenu={(e) => e.preventDefault()}
>
	{#each menu as group, groupIndex (group.title ?? groupIndex)}
		{#if groupIndex > 0}<hr />{/if}
		{#if group.title}<p class="label-section head">{group.title}</p>{/if}
		{#each group.items as item, i (item === 'separator' ? `s${i}` : item.id)}
			{#if item === 'separator'}
				<hr />
			{:else}
				{@const index = choosable.indexOf(item)}
				<div class="rowwrap" class:sub={'items' in item}>
					<button
						class="row"
						tabindex="-1"
						data-row={index}
						class:here={index >= 0 && index === cursor}
						class:danger={item.danger}
						role={'items' in item ? 'menuitem' : item.on === undefined ? 'menuitem' : 'menuitemcheckbox'}
						aria-haspopup={'items' in item ? 'menu' : undefined}
						aria-expanded={'items' in item ? openSub === item.id : undefined}
						aria-checked={item.on === undefined ? undefined : item.on}
						disabled={Boolean(item.off)}
						title={item.off || item.explain}
						onpointerenter={() => {
							if (index >= 0) cursor = index;
							openSub = 'items' in item ? item.id : null;
							subCursor = -1;
						}}
						onclick={() => choose(item)}
					>
						{#if ticks}
							<span class="check" aria-hidden="true">
								{#if item.on}<Icon name="check" />{/if}
							</span>
						{/if}
						{#if icons && item.icon}<ArrangeIcon name={item.icon} size={19} />{/if}
						<span class="text">{item.label}</span>
						{#if 'items' in item}
							<span class="arrow" aria-hidden="true"><Icon name="chevron-right" /></span>
						{:else if item.key}
							<span class="key mono">{item.key}</span>
						{/if}
					</button>

					{#if 'items' in item && openSub === item.id}
						<!-- The submenu opens to the right, or to the left when there is no
						     room. `grid` is for aligning: eight icons in two rows of four,
						     exactly as they stood in the panel, so the muscle-memory order
						     survives. -->
						<div
							class="submenu"
							class:grid={item.grid}
							{@attach beside}
							role="menu"
							aria-label={item.label}
						>
							{#each item.items as child (child.id)}
								<button
									class="row"
									tabindex="-1"
									data-at={children.indexOf(child)}
									class:tile={item.grid}
									role="menuitem"
									disabled={Boolean(child.off)}
									title={child.off || child.label}
									aria-label={child.label}
									onclick={() => choose(child)}
								>
									{#if item.grid && child.icon}
										<ArrangeIcon name={child.icon} size={19} />
									{:else}
										{#if item.items.some((one) => one.on !== undefined)}
											<span class="check" aria-hidden="true">{#if child.on}<Icon name="check" />{/if}</span>
										{/if}
										<span class="text">{child.label}</span>
										{#if child.key}<span class="key mono">{child.key}</span>{/if}
									{/if}
								</button>
							{/each}
						</div>
					{/if}
				</div>
			{/if}
		{/each}
	{/each}
</div>

<style>
	.backdrop {
		position: fixed;
		inset: 0;
		/* Above a dialog's own backdrop (`--z-dialog`, tokens.css): a row inside a
		 * window can open one of these (the ⋮ menu in Projects and Series, the
		 * material picker's row menu), and a lower number here put the dialog's
		 * backdrop on top of the menu's own rows — clickable to the eye, dead to the
		 * pointer. Measured: `elementFromPoint` on "Rename" in the Projects window
		 * answered the dialog's `.backdrop`, not the row. */
		z-index: calc(var(--z-dialog) + 10);
	}
	.menu {
		position: fixed;
		z-index: calc(var(--z-dialog) + 11);
		min-width: 232px;
		max-width: 320px;
		padding: var(--space-1);
		background: var(--surface-1);
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
		box-shadow: var(--shadow-float);
		font-size: var(--text-sm);
	}
	/* A long menu scrolls rather than running off the screen (the tool rail's on a short
	   tablet). A submenu is `fixed`, so this box does not clip it. */
	.menu {
		max-height: calc(100vh - 2 * var(--space-2));
		overflow-y: auto;
	}
	/* Opened with the pointer the menu itself has the focus, so the keys reach it; from
	   the keyboard its first row has. No `outline: none` on either: a menu with the focus
	   and no sign of it is a keyboard user's dead end. */
	/* The heading is `.label-section` (tokens.css); this only places it. */
	.head {
		margin: var(--space-1) var(--space-2) 2px;
	}
	hr {
		margin: var(--space-1) var(--space-1h);
		border: none;
		border-top: 1px solid var(--line);
	}
	.rowwrap {
		position: relative;
	}
	.row {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		width: 100%;
		min-height: max(32px, var(--target-min));
		padding: var(--space-1h) var(--space-2);
		border-radius: var(--radius-field);
		text-align: left;
		color: var(--text-1);
		background: none;
		border: none;
	}
	/* Hover and keyboard get the same marking: there is one "you are here", not a
	   mouse version and a keyboard version. */
	.row.here:not(:disabled) {
		background: var(--surface-2);
	}
	/* Drained, not faded: the reason is in the tooltip, and the row has to stay
	   readable to be learned where it is. */
	.row:disabled {
		color: var(--text-2);
		cursor: not-allowed;
	}
	.row.danger:not(:disabled) {
		color: var(--danger);
	}
	.row.danger.here:not(:disabled) {
		background: var(--danger-tint);
	}
	.check {
		flex: none;
		display: grid;
		place-items: center;
		width: 16px;
		color: var(--accent);
	}
	.text {
		flex: 1;
		min-width: 0;
	}
	/* The shortcut sits right, in its own column, and is grey: it is a hint, not
	   the name of the row. */
	.key {
		flex: none;
		font-size: var(--text-xs);
		color: var(--text-2);
		letter-spacing: 0.02em;
	}
	.arrow {
		flex: none;
		display: grid;
		color: var(--text-2);
	}
	.submenu {
		position: fixed;
		min-width: 200px;
		padding: var(--space-1);
		background: var(--surface-1);
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
		box-shadow: var(--shadow-float);
		z-index: 2;
	}
	.submenu.grid {
		display: grid;
		grid-template-columns: repeat(4, 34px);
		gap: 2px;
		min-width: 0;
	}
	.row.tile {
		display: grid;
		place-items: center;
		width: 34px;
		height: 34px;
		padding: 0;
		color: var(--text-1);
	}
</style>
