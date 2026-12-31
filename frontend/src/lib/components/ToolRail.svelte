<script lang="ts">
	export type Tool =
		| 'select'
		| 'nodes'
		| 'measure'
		| 'pen'
		| 'rect'
		| 'circle'
		| 'line'
		| 'point'
		| 'text';

	import { t } from '$lib/i18n/index.svelte';
	import Menu from './Menu.svelte';
	import type { Action, Menu as MenuList } from '$lib/actions';

	let {
		tool = $bindable(),
		canEdit = false,
		writeOff = undefined,
		compact = false,
		files = false,
		projectInRail = false,
		projectMenu = [],
		onOpenGrid,
		onOpenLibrary,
		onPlaceImage,
		onOpenGenerators,
		onOpenClipart,
		onOpenSeries,
		controllerShown = false,
		controllerOff = undefined,
		onOpenController
	}: {
		tool: Tool;
		canEdit?: boolean;
		/** Why a write cannot be sent now — `writeRefusal` in `$lib/actions`, worked out
		 *  once by the page so the rail, the bar and the menu say the same thing. */
		writeOff?: string;
		/** Tablet: the rail carries the tablet tasks, the rest lives in the menu. */
		compact?: boolean;
		/** Tablet: Add a design… and Export get a File group in the More menu as well, because
		 *  the empty bed's tablet sentence sends you to More for them. */
		files?: boolean;
		/** Below 880px the project button no longer fits in the top bar beside the
		 *  material; then the whole project menu lives here, *with* its words. Above
		 *  that it is in the bar and does not belong here — two places for the same
		 *  action only raises the question which one is the real one. */
		projectInRail?: boolean;
		/** The rows of the top bar's project menu: `projectMenu` in `$lib/actions`, so a
		 *  narrow screen has the same orders and not a second, hand-built copy. */
		projectMenu?: MenuList;
		onOpenGrid?: () => void;
		onOpenLibrary?: () => void;
		onPlaceImage?: (file: File) => void;
		onOpenGenerators?: () => void;
		onOpenClipart?: () => void;
		onOpenSeries?: () => void;
		/** Is the active machine a Ruida (`capabilities.controller.files`)? Only then is
		 *  "On the machine" a door here: every other laser has no files to read. */
		controllerShown?: boolean;
		/** Why it cannot be opened now — `controllerRefusal` in `$lib/controller`, the rule
		 *  the canvas menu reads as well. */
		controllerOff?: string;
		onOpenController?: () => void;
	} = $props();

	// Every tool draws on a click on the bed; selecting is the resting state.
	// The label comes from the catalogue at read time, not at module load, so it
	// follows the language.
	/**
	 * Which tools make something, and which only look.
	 *
	 * A mode is free to choose; what costs a write is what the mode then does. With no
	 * server behind the app, choosing "rectangle" leads to a drag that cannot arrive —
	 * so those go dead and say why. Selecting, dragging a node and measuring need
	 * nothing from the server and stay, because an app that greys everything looks
	 * broken when only the connection is.
	 */
	const MAKES: Tool[] = ['rect', 'circle', 'line', 'point', 'pen', 'text'];

	let TOOLS = $derived<{ id: Tool; label: string; path: string }[]>([
		{ id: 'select', label: t('rail.tool.select'), path: 'M4 3l7 18 2.5-7.5L21 11z' },
		{
			id: 'nodes',
			// The same tool twice, said the first user who really used this rail — and
			// they were right about what they *saw*. This icon was a diagonal stroke
			// with three 1.75px dots on it; at 18px those dots vanish and what is left
			// is a stroke indistinguishable from "Line" (M4 20L20 4). Now a curve with
			// square handles: the shape every node tool carries, and not a stroke.
			label: t('rail.tool.nodes'),
			path: 'M5 18C5 8 19 8 19 18M3 16h4v4H3zM17 16h4v4h-4zM10 8.5h4v4h-4z'
		},
		{ id: 'rect', label: t('rail.tool.rect'), path: 'M4 6h16v12H4z' },
		{ id: 'circle', label: t('rail.tool.circle'), path: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16z' },
		{ id: 'line', label: t('rail.tool.line'), path: 'M4 20L20 4' },
		// A ring around a filled centre, and not a plain dot: at 18 px a single dot is a
		// smudge, and the ring says "one spot" the way a crosshair does. Beside Line
		// because a point is what is left of a line.
		{
			id: 'point',
			label: t('rail.tool.point'),
			path: 'M12 5a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z'
		},
		{ id: 'pen', label: t('rail.tool.pen'), path: 'M4 20l4-1 11-11-3-3L5 16z' },
		{ id: 'text', label: t('rail.tool.text'), path: 'M5 6h14M12 6v13' },
		{ id: 'measure', label: t('rail.tool.measure'), path: 'M3 15L15 3l6 6L9 21z M7 11l2 2M11 7l2 2' }
	]);

	// On the tablet the windows you need beside the machine come first, and the tools get
	// the room that is left: with only two of them in sight there was a hand's width of
	// empty rail between those and the windows, and a text was three taps away. The order
	// in which they come, not the order in which they stand.
	const FIRST: Tool[] = ['select', 'rect', 'circle', 'text', 'line', 'pen', 'nodes', 'measure', 'point'];
	// On a touch screen hover does not exist, so the tooltip does not exist: five
	// nameless glyphs are five guesses there. Short labels do fit.
	// The explanation belongs in the tooltip, not in a 260px menu row: as a whole
	// sentence the row broke over two lines and the rest sank out of view.
	let SHORT = $derived<Partial<Record<Tool, string>>>({
		select: t('rail.tool.select'),
		rect: t('rail.tool.rect'),
		nodes: t('rail.tool.nodes.short'),
		pen: t('rail.tool.pen.short'),
		point: t('rail.tool.point.short')
	});

	/** Why this mode cannot be chosen now, or nothing. One rule for the rail and its menu. */
	function toolOff(item: { id: Tool; label: string }): string | undefined {
		if (item.id === 'select') return undefined;
		if (!canEdit) return t('rail.needsToken', { label: item.label });
		if (MAKES.includes(item.id) && writeOff) return writeOff;
		return undefined;
	}
	/** Why a window that writes cannot be opened now. */
	let launchOff = $derived(!canEdit ? t('reason.needsToken') : writeOff);

	/** The one hidden file field behind "Place image", on the rail and in its menu. */
	let imageInput = $state<HTMLInputElement | null>(null);

	/**
	 * The windows this rail opens, described once: the rail shows them with their name
	 * and what does not fit is a row in the More menu.
	 *
	 * A name under each, on a desk too: seven icons without a word were seven guesses, and
	 * a tooltip answers only somebody who already points at one. The two you need beside
	 * the machine come first, so that on a low screen it is the adders that move to More —
	 * the same split the tablet has.
	 */
	type Door = {
		id: string;
		/** Under the icon. */
		short: string;
		/** In the menu, where there is room for the verb. */
		label: string;
		title: string;
		off?: string;
		run: () => void;
		path: string;
		/** The name takes two lines. */
		tall?: boolean;
	};
	const why = (title: string, off?: string) => (off ? `${title} — ${off}` : title);
	let doors = $derived.by<Door[]>(() => {
		const list: Door[] = [
			{
				id: 'library',
				short: t('rail.library.short'),
				label: t('library.title'),
				title: t('library.title'),
				off: writeOff,
				run: () => onOpenLibrary?.(),
				path: 'M4 5h6v14H4zM14 5h6v14h-6zM4 9h6M14 9h6'
			},
			{
				id: 'grid',
				short: t('testgrid.title'),
				label: t('testgrid.title'),
				title: t('testgrid.title'),
				off: launchOff,
				run: () => onOpenGrid?.(),
				path: 'M3.5 3.5h17v17h-17z M9.2 3.5v17M14.8 3.5v17M3.5 9.2h17M3.5 14.8h17'
			}
		];
		// What the Ruida keeps in its own memory. Only for a Ruida — no other laser has
		// files to read — and read-only: a stored file is started on the machine's panel.
		if (controllerShown)
			list.push({
				id: 'controller',
				short: t('controller.files.short'),
				label: t('controller.files.title'),
				title: t('controller.files.title'),
				off: controllerOff,
				run: () => onOpenController?.(),
				// The controller's panel: a box with a screen and the list of files on it.
				path: 'M3.5 4.5h17v15h-17z M7 8.5h10 M7 12h10 M7 15.5h6',
				tall: true
			});
		return [
			...list,
			// Placing an image adds to the design; "Open" *replaces* it.
			{
				id: 'place-image',
				short: t('rail.placeImage.short'),
				label: t('rail.placeImage'),
				title: t('rail.placeImage'),
				off: canEdit ? undefined : t('reason.needsToken'),
				run: () => imageInput?.click(),
				path: 'M4.5 5h15a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zM3.5 16l4.5-4 3.5 3 4-5 5 6'
			},
			{
				id: 'generators',
				short: t('rail.generators.short'),
				label: t('rail.generators.short'),
				title: t('rail.generators'),
				off: launchOff,
				run: () => onOpenGenerators?.(),
				path: 'M12 3l7 4v10l-7 4-7-4V7zM12 3v18M5 7l7 4 7-4'
			},
			{
				id: 'clipart',
				short: t('rail.clipart.short'),
				label: t('clipart.title'),
				title: t('rail.clipart'),
				off: launchOff,
				run: () => onOpenClipart?.(),
				path: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L21 21M8 10.5h5M10.5 8v5'
			},
			// One design burned once per row of a list: a workspace you search and compare
			// in, so a window of its own. On a touch screen this is its only door.
			{
				id: 'series',
				short: t('rail.series.short'),
				label: t('rail.series.short'),
				title: t('rail.series'),
				off: launchOff,
				run: () => onOpenSeries?.(),
				path: 'M7.5 3.5h13v6h-13zM3.5 11.5h13v9h-13zM6.5 16h7'
			}
		];
	});

	/**
	 * How many of them fit, on a desk: counted with the measures of the style below, from
	 * the height the rail really has. A button that hangs half under the status bar is a
	 * button nobody presses.
	 */
	const TOOL = 40;
	const GAP = 4;
	const DOOR = 46;
	const TALL = 58;
	let height = $state(0);
	let fitting = $derived.by(() => {
		if (compact) return controllerShown ? 3 : 2;
		if (!height) return doors.length;
		// The rail's own padding, the modes, and the rule above the windows.
		let left = height - 16 - (TOOLS.length * (TOOL + GAP) - GAP) - 9;
		const heights = doors.map((door) => (door.tall ? TALL : DOOR) + GAP);
		if (heights.reduce((sum, one) => sum + one, 0) <= left) return doors.length;
		left -= DOOR + GAP;
		let n = 0;
		while (n < heights.length && heights[n] <= left) left -= heights[n++];
		return Math.max(1, n);
	});
	let shownDoors = $derived(doors.slice(0, fitting));
	let hiddenDoors = $derived(doors.slice(fitting));
	let hasMore = $derived(compact || hiddenDoors.length > 0);

	/** A button on a tablet with the room under it, and the ones whose name takes two lines. */
	const SLOT = 52 + 12;
	const TALL_SLOT = 64 + 12;
	let core = $derived.by(() => {
		if (!compact || !height) return FIRST.slice(0, 2);
		// The rail's own padding, the windows with More and the two rules between them.
		const windows = shownDoors.reduce((sum, door) => sum + (door.tall ? TALL_SLOT : SLOT), 0);
		const left = height - 16 - windows - 52 - 34;
		return FIRST.slice(0, Math.max(2, Math.floor(left / SLOT)));
	});
	let visible = $derived(compact ? TOOLS.filter((t) => core.includes(t.id)) : TOOLS);
	let hidden = $derived(compact ? TOOLS.filter((t) => !core.includes(t.id)) : []);

	/**
	 * The More menu is the app's one menu (`Menu.svelte`): the same rows, the same arrow
	 * keys, Escape, and a tap outside to close it. It used to be a hand-built copy that
	 * looked like it and walked like nothing — Tab was the only way through it.
	 */
	let more = $state<{ x: number; y: number } | null>(null);
	$effect(() => {
		if (!hasMore) more = null;
	});

	let moreMenu = $derived.by<MenuList>(() => {
		const groups: MenuList = [];
		if (hidden.length)
			groups.push({
				title: t('rail.group.tools'),
				items: hidden.map((item) => ({
					id: `tool-${item.id}`,
					label: SHORT[item.id] ?? item.label,
					explain: item.label,
					on: tool === item.id,
					off: toolOff(item),
					run: () => (tool = item.id)
				}))
			});
		if (hiddenDoors.length)
			groups.push({
				title: t('rail.group.add'),
				items: hiddenDoors.map((door) => ({
					id: door.id,
					label: door.label,
					explain: door.title,
					off: door.off,
					run: door.run
				}))
			});
		// Below 880px the whole project menu; between that and 1200 only the two rows
		// that work on the sheet, because the project button in the bar has the rest.
		const fileRows = projectInRail
			? projectMenu.flatMap((group) => group.items)
			: projectMenu
					.flatMap((group) => group.items)
					.filter((row) => row !== 'separator' && ['sheet.add', 'project.export'].includes(row.id));
		if (files && fileRows.length) groups.push({ title: t('rail.group.file'), items: fileRows });
		return groups;
	});

	function openMore(button: HTMLElement) {
		if (more) {
			more = null;
			return;
		}
		const box = button.getBoundingClientRect();
		// Beside the rail, its bottom edge level with the button: the menu sits next to
		// the finger that opened it and does not cover the sheet bar above.
		more = { x: box.right + 8, y: box.bottom };
	}
</script>

<nav class="rail" class:compact bind:clientHeight={height} aria-label={t('rail.aria')}>
	<!-- The modes: what the next click on the bed does. One of them is always chosen. -->
	<div class="group modes" role="group" aria-label={t('rail.group.tools')}>
		{#each visible as item (item.id)}
			{@const off = toolOff(item)}
			<button
				class="tool"
				aria-pressed={tool === item.id}
				title={!off ? item.label : off === writeOff ? `${item.label} — ${off}` : off}
				disabled={Boolean(off)}
				onclick={() => (tool = item.id)}
			>
				<svg class="icon-svg" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
					<path d={item.path} />
				</svg>
				{#if compact}<span class="name">{SHORT[item.id] ?? item.label}</span>{/if}
			</button>
		{/each}
	</div>

	<!-- The windows: places you open, not modes you are in. Below a rule and at the foot
	     of the rail, so the column reads as two kinds of thing and not as fifteen of one.
	     What does not fit, and on a tablet the rest of the modes and the files, is behind
	     More. -->
	<div class="group windows" role="group" aria-label={t('rail.group.windows')}>
		<hr />
		{#each shownDoors as door (door.id)}
			<button
				class="tool door"
				class:tall={door.tall}
				aria-label={door.label}
				title={why(door.title, door.off)}
				disabled={Boolean(door.off)}
				onclick={door.run}
			>
				<svg class="icon-svg" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d={door.path} /></svg>
				<span class="name">{door.short}</span>
			</button>
		{/each}
		{#if hasMore}
			{#if compact}<hr />{/if}
			<button
				class="tool door"
				class:on={more !== null}
				aria-expanded={more !== null}
				aria-haspopup="menu"
				aria-label={t('rail.more.aria')}
				title={t('rail.more.aria')}
				onclick={(e) => openMore(e.currentTarget as HTMLElement)}
			>
				<svg class="icon-svg" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="12" r="1.6" fill="currentColor" /><circle cx="12" cy="12" r="1.6" fill="currentColor" /><circle cx="19" cy="12" r="1.6" fill="currentColor" /></svg>
				<span class="name">{t('rail.more')}</span>
			</button>
		{/if}
	</div>

	<input
		bind:this={imageInput}
		class="hidden-file"
		type="file"
		tabindex="-1"
		aria-label={t('rail.placeImage')}
		accept=".png,.jpg,.jpeg,.gif,.bmp,.webp"
		disabled={!canEdit}
		onchange={(e) => {
			const input = e.currentTarget as HTMLInputElement;
			const file = input.files?.[0];
			input.value = '';
			if (file) onPlaceImage?.(file);
		}}
	/>
</nav>

{#if more}
	<Menu menu={moreMenu} label={t('rail.more')} x={more.x} y={more.y} upward onClose={() => (more = null)} />
{/if}

<style>
	.rail {
		width: var(--rail-width);
		flex: none;
		display: flex;
		flex-direction: column;
		align-items: center;
		padding: var(--space-2) 0;
		background: var(--surface-1);
		border-right: 1px solid var(--line);
		position: relative;
	}
	.group {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: var(--space-1);
	}
	/* The windows stand at the foot of the rail, so the free room falls between the two
	   kinds and not inside either. */
	.windows {
		margin-top: auto;
		padding-top: var(--space-2);
	}
	/* With a glove on you do not hit the middle. 4px between two 44px targets makes
	   the neighbour as likely as the target; DESIGN-SYSTEM demands 12. Tablet only:
	   on the desktop there are sixteen of them in the same column. */
	/* The width itself lives in tokens.css (--rail-width): the camera bar in +page.svelte
	   and the alarm reckon with it too. */
	.rail.compact .group {
		gap: var(--space-3);
	}
	/* The windows carry their name at every width. The heights are the ones the script
	   counts with (`DOOR`, `TALL`). */
	.tool.door {
		flex-direction: column;
		gap: 2px;
		width: 76px;
		height: 46px;
	}
	.tool.door.tall {
		height: 58px;
	}
	.rail.compact .tool {
		flex-direction: column;
		gap: 2px;
		width: 76px;
		height: auto;
		min-height: max(52px, var(--target-min));
		padding: var(--space-1h) 2px;
	}
	.name {
		font-size: var(--text-xs);
		line-height: 1.1;
		text-align: center;
	}
	.tool {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 40px;
		height: 40px;
		border-radius: var(--radius-field);
		color: var(--text-2);
		transition: background var(--transition);
	}
	.tool:hover:not(:disabled) {
		background: var(--surface-2);
		color: var(--text-1);
	}
	/* Drained, not faded: the icon is mixed toward the panel instead of made
	   see-through (3:1 is not asked of a disabled control), the reason is in the
	   tooltip, and the label under it on a tablet stays readable in --text-2. */
	.tool:disabled {
		color: color-mix(in srgb, var(--text-2) 45%, var(--surface-1));
		cursor: not-allowed;
	}
	.tool:disabled .name {
		color: var(--text-2);
	}
	.tool[aria-pressed='true'],
	.tool.on {
		background: var(--accent-tint);
		color: var(--accent);
	}
	/* The icon may be accent — that is a graphical element and 1.4.11 asks 3:1
	   there, which it makes. The label may not: accent on a 12% accent tint comes
	   out at 3.76:1 and 13px text asks 4.5. The active state stays doubly encoded
	   through the tint, the icon and aria-pressed (c2-pixels). */
	.tool[aria-pressed='true'] .name,
	.tool.on .name {
		color: var(--text-1);
	}
	.hidden-file {
		position: absolute;
		width: 0;
		height: 0;
		opacity: 0;
		pointer-events: none;
	}
	hr {
		width: 56px;
		border: none;
		border-top: 1px solid var(--line);
		margin: 0;
	}
</style>