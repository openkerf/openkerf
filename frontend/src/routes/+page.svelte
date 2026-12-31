<script lang="ts">
	import { sheetLabel } from '$lib/sheet-name';
	import { onMount, tick, untrack } from 'svelte';
	import { replaceState } from '$app/navigation';
	import { page } from '$app/stores';
	import { formatDuration, headIsHeld, heardAt, jobBusy, jobLabel, jobPhase, machineState, mayLeaveWorkArea, progressIsLive, transportAllowed } from '$lib/api';
	import { burnScreen } from '$lib/burn.svelte';
	import { screen } from '$lib/screen.svelte';
	import { Controller } from '$lib/control.svelte';
	import {
		DEFAULT_BRIDGES,
		DesignStore,
		bridgeSummary,
		drawnLayers,
		elementName,
		isDesignSignal,
		type DesignElement
	} from '$lib/design.svelte';
	import { EditController } from '$lib/edits.svelte';
	import { saveFile } from '$lib/saving';
	import type { Tool } from '$components/ToolRail.svelte';
	import { LibraryStore } from '$lib/library.svelte';
	import { ProjectsStore } from '$lib/projects.svelte';
	import { StatusConnection } from '$lib/status.svelte';
	import { connection } from '$lib/connection.svelte';
	import { shown } from '$lib/shown.svelte';
	import { gridRun, gridShapes, otherWork } from '$lib/gridrun.svelte';
	import { windowForms } from '$lib/window-forms.svelte';
	import type { Box } from '$lib/free-spot';
	import Canvas from '$components/Canvas.svelte';
	import DesignPanel from '$components/DesignPanel.svelte';
	import LayersPanel from '$components/LayersPanel.svelte';
	import BurnScreen from '$components/BurnScreen.svelte';
	import CutPath from '$components/CutPath.svelte';
	import JobPanel from '$components/JobPanel.svelte';
	import StatusBar from '$components/StatusBar.svelte';
	import ToolRail from '$components/ToolRail.svelte';
	import Dialog, { dialogs } from '$components/Dialog.svelte';
	import Projects from '$components/Projects.svelte';
	import NameProject from '$components/NameProject.svelte';
	import Versions from '$components/Versions.svelte';
	import Message from '$components/Message.svelte';
	import Notice from '$components/Notice.svelte';
	import { passes } from '$lib/passing.svelte';
	import MaterialLibrary from '$components/MaterialLibrary.svelte';
	import ControllerFiles from '$components/ControllerFiles.svelte';
	import TabletAccess from '$components/TabletAccess.svelte';
	import Generators from '$components/Generators.svelte';
	import CameraCalibration from '$components/CameraCalibration.svelte';
	import Clipart from '$components/Clipart.svelte';
import Series from '$components/Series.svelte';
	import SheetPage from '$components/SheetPage.svelte';
	import SheetTabs from '$components/SheetTabs.svelte';
	import MaterialStart from '$components/MaterialStart.svelte';
	import SheetMaterial from '$components/SheetMaterial.svelte';
	import JobStart from '$components/JobStart.svelte';
	import { SheetStore } from '$lib/sheets.svelte';
	import { CameraStore } from '$lib/camera.svelte';
	import { TilingStore } from '$lib/tiling.svelte';
import { SeriesStore } from '$lib/series.svelte';
	import TestGridWindow from '$components/TestGridWindow.svelte';
	import TopBar from '$components/TopBar.svelte';
	import ActionBar from '$components/ActionBar.svelte';
	import HowItCameOut from '$components/HowItCameOut.svelte';
	import Menu from '$components/Menu.svelte';
	import Icon from '$components/Icon.svelte';
	import PanelPage from '$components/PanelPage.svelte';
	import CornersPage from '$components/CornersPage.svelte';
	import OffsetPage from '$components/OffsetPage.svelte';
	import StencilPage from '$components/StencilPage.svelte';
	import TextPage from '$components/TextPage.svelte';
	import { PanelPages, type PageId } from '$lib/panel-page.svelte';
	import {
		KEYS,
		comboOf,
		barMenu,
		writeRefusal,
	canvasMenu,
		keyLabel,
		nodeMenu,
		objectMenu,
		historyActions,
		arrangeActions,
		alignActions,
		projectMenu as projectRows,
		type Action,
		type Context as ActionContext,
		type Handlers,
		type NodeContext,
		type NodeHandlers,
		type Menu as MenuList
	} from '$lib/actions';
	import { controllerRefusal } from '$lib/controller';
	import { again, i18n, keep, t } from '$lib/i18n/index.svelte';
	import { apiError } from '$lib/i18n/core.ts';
	import { currentLayer, isGridLayer, layerLabel } from '$lib/layers';
	import AlarmCard from '$components/AlarmCard.svelte';
	import NotificationCard from '$components/NotificationCard.svelte';
	import { Notifications, Watchdog } from '$lib/notifications.svelte';

	const status = new StatusConnection();
	const control = new Controller(() => status.device);
	// Decision B3: reporting yes, intervening no. The watchdog reads the status and
	// decides when there is something to say; it sends nothing to the machine.
	const notifications = new Notifications();
	const watchdog = new Watchdog(notifications);
	/** The prompt card: only on screen just after a job has started. */
	let promptOpen = $state(false);
	const design = new DesignStore();
	const token = () =>
		typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '');
	const library = new LibraryStore(token);
	const projects = new ProjectsStore();
	/** What the engine reads as a drawing. */
	const DESIGN_FILES =
		'.svg,.dxf,.rd,.egv,.gcode,.nc,.lbrn,.lbrn2,.ezd,.xcs,.png,.jpg,.jpeg,.gif,.bmp';
	// Two roads bring the open project and whether it is saved: every design snapshot, and
	// the live connection, which says it the moment that changes.
	$effect(() => projects.follow(design.design));
	$effect(() => projects.follow(status.snapshot));
	$effect(() => shown.see(design.design?.work));
	// What the server has on the bed goes along too. Not every change gives a signal, and
	// this page may only say "ready to burn" about what it shows.
	let onTheBed = $derived(status.snapshot?.work);
	$effect(() => {
		if (onTheBed && onTheBed !== untrack(() => shown.work)) void design.load();
	});
	shown.onChanged = () => void design.load();
	const edits = new EditController(() =>
		typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '')
	);

	let canEdit = $derived(!control.tokenProbleem);
	let hasSelection = $derived(design.selectedIds.length > 0);
	let tool = $state<Tool>('select');
	// Cropping: the next drag frame crops the selected image.
	let cropping = $state(false);

	// Below 1200px the app takes the tablet layout: larger text, a panel that folds
	// away, the machine buttons in the top bar.
	let width = $state(1440);
	let tablet = $derived(width < 1200);
	// Below this width the file buttons no longer fit *beside* the machine controls in
	// the top bar; they move to the rail menu then. Since the sheet's material is in
	// the bar (decision B1) that bound is no longer at 950 but at the whole tablet
	// width: measured, the bar otherwise ran 99px over the edge at 1024, and then the
	// start button is off screen. What you burn into weighs more than a file button one
	// tap away in the rail menu.
	let narrow = $derived(tablet);
	// Below 880px the project button in the bar costs the material's name (measured:
	// 63px → 40px at 850, → 7px at 768). There the project lives in the rail menu;
	// above it, it is in the bar. See the media query in TopBar.svelte.
	let projectInRail = $derived(width < 880);
	// `krap` used to be here: below 1500px the project pair disappeared from the bar
	// and lived only in the rail menu. That was exactly where the user did not find it.
	// The pair is now one "Project" button with a menu, which fits in the bar at every
	// width — so there is no tight state any more.
	/**
	 * On the smallest tablet the panel starts closed (gap B2), unless it lies under the bed.
	 *
	 * The panel scales with the window, so it is never wider than the canvas — but
	 * below 850px the bed keeps less than 400px, and then the first thing you see is a
	 * sliver of work area beside a full form. The grip beside it is one tap, and on a
	 * tablet start/pause/stop are in the top bar anyway. Only on opening: after that the
	 * user decides.
	 */
	let panelOpen = $state(true);
	// The pointer position lives in the canvas but belongs in the status bar: that is
	// where you look for it.
	let pointerMm = $state<{ x: number; y: number } | null>(null);
	/** Height of the action bar plus the sheet bar; the alarm card hangs below it. */
	let topEdgeHeight = $state(0);
	$effect(() => {
		if (typeof document === 'undefined') return;
		document.documentElement.style.setProperty('--topedge-height', `${topEdgeHeight}px`);
		return () => document.documentElement.style.removeProperty('--topedge-height');
	});
	/** What the panel takes of the window: a message stays beside it. Zero when it is folded in. */
	let panelRoom = $state(0);
	let panelHeight = $state(0);
	$effect(() => {
		const beside = screen.panelBelow ? 0 : panelRoom;
		document.documentElement.style.setProperty('--panel-room', `${beside}px`);
		const under = screen.panelBelow ? panelHeight : 0;
		document.documentElement.style.setProperty('--panel-under', `${under}px`);
		return () => {
			document.documentElement.style.removeProperty('--panel-room');
			document.documentElement.style.removeProperty('--panel-under');
		};
	});
	/** The material the test grid dialog opens with, when you jump there from the
	    library. */
	let gridMaterial = $state<number | null>(null);

	// The wow moment. Only on the edge from not-running to running, and gone again
	// afterwards — otherwise it is decoration rather than a message.
	let wow = $state(false);
	let wasRunning = false;
	function celebrate() {
		wow = true;
		setTimeout(() => (wow = false), 900);
		// The only moment the permission question means anything: something is burning
		// now, so there will be something to report. On loading the app the same
		// question would come without an occasion — and that refusal is final.
		if (notifications.shouldAsk) promptOpen = true;
		watchdog.started();
	}
	control.onStopped = () => burnScreen.stopped();
	/** A setting has become tested: the library, the layers and the Burn tab all say so. */
	const outcomeKept = () => Promise.all([library.load(), design.load()]);
	const HOW_IT_ENDED = {
		done: 'burn.last.done',
		stopped: 'burn.last.stopped',
		failed: 'burn.last.failed',
		over: 'burn.last.over'
	} as const;
	control.onStarted = () => {
		gridRun.started();
		celebrate();
	};
	$effect(() => {
		const now = Boolean(status.activeJob?.running);
		// It should celebrate even when somebody else started it (another browser, the console).
		if (now && !wasRunning) celebrate();
		wasRunning = now;
	});
	// What is switched on for the chosen image. Comes from the API, because the recipe
	// lives on the node in the engine — not in the browser.
	let imageState = $state<Record<string, unknown> | null>(null);

	async function loadImageState() {
		const id = design.selectedId;
		const element = design.elements.find((e) => e.id === id);
		if (!id || !element?.image) {
			imageState = null;
			return;
		}
		const response = await fetch(`/api/design/elements/${encodeURIComponent(id)}/image`);
		imageState = response.ok ? await response.json() : null;
	}

	async function setImage(body: Record<string, unknown>) {
		const id = design.selectedId;
		if (!id) return;
		await edits.send(`/api/design/elements/${encodeURIComponent(id)}/image`, body);
		await design.load();
		await loadImageState();
	}
	let libraryOpen = $state(false);
	// Which layer a setting should land on, when the library was opened from one.
	let libraryLayer = $state<string | null>(null);
	let generatorsOpen = $state(false);
	let clipartOpen = $state(false);
	let seriesOpen = $state(false);
	const sheets = new SheetStore(() => localStorage.getItem('openkerf.token') ?? '');
	let calibrateOpen = $state(false);
	const camera = new CameraStore(() => localStorage.getItem('openkerf.token') ?? '');
	const tiling = new TilingStore(token, () => status.device);
	// The list a series burns from. Beside the other stores, because three surfaces
	// read it — this window, the context panel and the run block in the Job panel —
	// and one of them gets it from the status payload rather than from its own load.
	const series = new SeriesStore(token, () => status.device);
	/** The window behind Open…, the one that asks a name, and the previous versions. */
	let projectsOpen = $state(false);
	let nameOpen = $state(false);
	let nameCopy = $state(false);
	let versionsOpen = $state(false);
	/** The hidden file field behind *From this computer…*. */
	let fileInput = $state<HTMLInputElement | null>(null);
	/** And the one behind *Add a design…*, which adds to the sheet instead. */
	let addInput = $state<HTMLInputElement | null>(null);
	// Other work on the bed: everything that is about the work is read again.
	projects.onReplaced = async () => {
		design.select(null);
		await Promise.all([design.load(), library.load(), sheets.load(), series.load()]);
	};
	/** Where the text tool was clicked; null while the page is about a text on the bed. */
	let textAt = $state<{ x: number; y: number } | null>(null);
	let estimate = $state<number | null>(null);
	let gridOpen = $state(false);
	/** "On the machine": the files a Ruida keeps, read from its controller. */
	let controllerOpen = $state(false);
	let tabletOpen = $state(false);
	let freshGrid = $state<number | null>(null);
	/** Which half of the test grid window is up: making one, or reading a burned one. */
	let gridView = $state<'make' | 'read'>('make');
	function readGrid(id: number | null = null) {
		if (id !== null) freshGrid = id;
		gridView = 'read';
		gridOpen = true;
	}
	function makeGrid() {
		gridView = 'make';
		gridOpen = true;
	}
	// From the drawn grid to the check on the Burn tab, and back when it has burned.
	function checkGrid(id: number, name: string) {
		gridOpen = false;
		gridRun.check(id, name);
		panelOpen = true;
		selectTab('job');
	}
	const inMm = (elements: DesignElement[]): Box[] => {
		const units = design.design?.units_per_mm ?? 1;
		return elements.flatMap(({ bounds }) => {
			if (!bounds) return [];
			const [x0, y0, x1, y1] = bounds.map((one) => one / units);
			return [{ x: x0, y: y0, width: x1 - x0, height: y1 - y0 }];
		});
	};
	/** Where a grid lies, from the drawing itself: its squares and all that is with them. */
	function gridBox(id: number): Box | null {
		const all = inMm(gridShapes(id, design.elements, design.operations));
		if (!all.length) return null;
		const x = Math.min(...all.map((one) => one.x));
		const y = Math.min(...all.map((one) => one.y));
		return {
			x,
			y,
			width: Math.max(...all.map((one) => one.x + one.width)) - x,
			height: Math.max(...all.map((one) => one.y + one.height)) - y
		};
	}
	gridRun.onRead = readGrid;
	/** Layers on or off for the burn of a grid; gives back which ones are that way now. */
	gridRun.onSwitch = async (layers, on) => {
		// In one go, so that one undo brings them all back.
		await edits.send('/api/design/operations/output', { ids: layers, output: on });
		await design.load();
		return layers.filter((id) => design.operations.find((op) => op.id === id)?.output !== !on);
	};
	$effect(() => {
		const others = otherWork(gridRun.id, design.elements, design.operations);
		const off = new Set(design.operations.filter((op) => !op.output).map((op) => op.id));
		untrack(() => {
			gridRun.others = others;
			// Switched on again in the Layers tab, or with undo: then it is not left out.
			if (gridRun.leftOut.some((id) => !off.has(id)))
				gridRun.leftOut = gridRun.leftOut.filter((id) => off.has(id));
		});
	});
	$effect(() => {
		gridRun.status(status.device, status.connected);
	});
	$effect(() => {
		gridRun.onBed(design.operations.flatMap((op) => (op.grid ? [op.grid.grid_id] : [])));
	});
	let sheetMaterial = $derived(
		library.materials.find((m) => m.id === sheets.active?.material_id)?.name ?? null
	);

	// Undo throws the engine's ids away (restored nodes come back without an id and get
	// different ones on renumbering). A kept selection could point at a *different*
	// element afterwards, so we let it go.
	async function history(action: 'undo' | 'redo') {
		const held = document.activeElement !== document.body;
		const result = action === 'undo' ? await edits.undo() : await edits.redo();
		if (result.idsInvalidated) design.select(null);
		await design.load();
		if (held) landFocus();
	}

	/** When what had the focus went with an edit: to what was said about it, else to the bed. */
	function landFocus() {
		void tick().then(() => {
			for (const place of ['.tidied button', '.stage [aria-haspopup="menu"]', '[role="tab"][tabindex="0"]']) {
				if (document.activeElement !== document.body) return;
				document.querySelector<HTMLElement>(place)?.focus();
			}
		});
	}

	async function setPosition(x: number, y: number) {
		const box = design.selectedSize;
		if (!box || !hasSelection || !canEdit) return;
		await edits.move(design.selectedIds, x - box.x, y - box.y);
		await design.load();
	}

	async function setSize(width: number, height: number) {
		const box = design.selectedSize;
		if (!box || !hasSelection || !canEdit) return;
		await edits.resize(design.selectedIds, box.x, box.y, width, height);
		await design.load();
	}

	async function nudge(dx: number, dy: number) {
		if (!hasSelection || !canEdit) return;
		await edits.move(design.selectedIds, dx, dy);
		await design.load();
	}

	async function openFile(file: File) {
		if (!canEdit) return;
		await importInto(file);
	}

	/**
	 * Importing adds to the sheet.
	 *
	 * It used to empty the bed first, and then ask whether that was allowed. That is
	 * what *opening* means, not what importing means: a sheet is a plate, and a plate
	 * holds more than one part — the second import threw away the first. There is
	 * nothing to ask any more, because nothing goes away.
	 *
	 * What did come in is selected, so it can be dragged into place straight away. On
	 * a sheet that already has work the new shapes land at the coordinates the file
	 * gives them, and that is often right on top of something; without a selection you
	 * would first be looking for what just arrived.
	 */
	async function importInto(file: File) {
		const result = await control.load(file);
		if (result === null) return;
		await design.load();
		const { added, unreadableTexts } = result;
		if (added.length) design.selectMany(added);
		// A label that did not come in outranks "imported and selected": it is the one
		// that would otherwise be found out at the machine.
		if (unreadableTexts.length) {
			layoutNotice = keep(() =>
				t('notice.import.textsMissing', {
					n: unreadableTexts.length,
					texts: i18n.list(unreadableTexts.map((text) => `“${text}”`))
				})
			);
			unread = layoutNotice;
			return;
		}
		// The API refuses a file without shapes, so an empty import does not get here;
		// the guard is there so a future route that does allow it says nothing rather
		// than "0 shapes imported".
		if (!added.length) return;
		layoutNotice = keep(() => t('notice.import.added', { n: added.length }));
	}

	/** Starting over; the library stays. The work on the bed is in its own project. */
	async function newProject() {
		if (canEdit) await projects.fresh();
	}

	/** *Try again* in the question about unsaved changes was tried, and saving still fails. */
	let stillNotSaved = $state(false);
	$effect(() => {
		if (!projects.blocked) stillNotSaved = false;
	});

	/** New, Open or whatever else was asked for before the question came. */
	async function goOn(how: 'again' | 'anyway') {
		if (projects.busy) return;
		const order = projects.blocked?.[how];
		projects.blocked = null;
		if (await order?.()) projectsOpen = versionsOpen = false;
	}

	/** ⌘S: in the file now, and a version of it. Work without a name gets one first. */
	async function saveProject() {
		if (projects.current?.name && !projects.current.untitled) await projects.save();
		else {
			nameCopy = false;
			nameOpen = true;
		}
	}
	function saveProjectAs() {
		// Nothing to copy from yet: then this is the first name.
		nameCopy = Boolean(projects.current?.name && !projects.current.untitled);
		nameOpen = true;
	}

	/** A write route whose refusal the caller shows itself; every other goes through `edits`. */
	async function post(path: string, body: unknown) {
		const token = localStorage.getItem('openkerf.token') ?? '';
		return fetch(path, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token ? { Authorization: `Bearer ${token}` } : {})
			},
			body: JSON.stringify(body)
		});
	}

	/** *From this computer…*: a project of its own, whatever kind of file it is. */
	async function openProject(file: File) {
		if (canEdit && (await projects.bring(file))) projectsOpen = false;
	}

	/** Placing adds too, and here that was always the case. */
	async function placeImage(file: File) {
		if (!canEdit) return;
		if ((await control.load(file)) !== null) await design.load();
	}

	async function draw(shape: Record<string, unknown>) {
		if (!canEdit) return;
		const had = new Set(design.elements.map((e) => e.id));
		const result = await edits.draw(shape);
		if (result.ok) {
			await design.load();
			// Back to selecting: one shape per click is more predictable than
			// accidentally leaving a row of shapes behind.
			//
			// Except for a point, where a row of them is the whole idea: points are
			// placed for perforating or for drill marks, and one alone is rarely the
			// job. Measured on three clicks with the general rule in force: one point
			// on the bed and the tool back on Select, so the second and third click
			// selected instead of placing. Escape or the Select button ends it, and the
			// rail shows which mode you are in, which is where a mode belongs.
			if (shape.type !== 'point') tool = 'select';
			// In hand at once: its size and place are in the panel, to type over.
			if (tool === 'select')
				design.selectMany(design.elements.filter((e) => !had.has(e.id)).map((e) => e.id));
		}
	}

	async function removeSelection() {
		if (!hasSelection || !canEdit) return;
		if (await edits.remove(design.selectedIds)) {
			design.select(null);
			await design.load();
		}
	}

	async function duplicateSelection() {
		if (!hasSelection || !canEdit) return;
		if (await edits.duplicate(design.selectedIds)) await design.load();
	}

	/** What the last tidy-up action did (split, layer, clean up). */
	let layoutNotice = $state<string | null>(null);
	/** Texts that did not come in with a file: found out here, or else at the machine. */
	let unread = $state<string | null>(null);
	// What went well goes by itself; what asks something, or went wrong, stays.
	/** Something that was asked for did not happen, or not for every shape. */
	let notAll = $state<string | null>(null);
	let warns = $derived(layoutNotice !== null && (layoutNotice === unread || layoutNotice === notAll));
	passes(() => !warns && layoutNotice, () => (layoutNotice = null));
	passes(() => projects.wentBack, () => (projects.wentBack = null));
	/** A notice about where something burns is true for this drawing and this selection only. */
	let burnsAt: { notice: string; about: string } | null = null;
	const aboutNow = () => `${design.design?.work} ${design.selectedIds.join()}`;
	$effect(() => {
		const now = aboutNow();
		untrack(() => {
			if (burnsAt && layoutNotice === burnsAt.notice && now !== burnsAt.about) layoutNotice = null;
		});
	});

	/** How many times a page has changed the shapes; "Restore" counts from there. */
	let applied = $state(0);

	/**
	 * What *Apply* on a page does: the edit, then the design, and only then the page away,
	 * so that the bed goes from the picture to the shape without the old one in between.
	 */
	async function applyPage(edit: () => Promise<{ select?: string[] } | null | false>) {
		if (!canEdit || edits.busy) return;
		const id = pages.open;
		pages.hold();
		const done = await edit();
		if (!done) {
			// Refused: the page says it where the value is, and once is enough.
			if (pages.open === id) pages.release();
			if (pages.open === id && edits.error) {
				pages.refuse(edits.error);
				edits.error = null;
			}
			return;
		}
		await design.load();
		if (done.select?.length) design.selectMany(done.select);
		applied += 1;
		if (pages.open === id) closePage();
	}

	const corners = (style: 'round' | 'chamfer', sizeMm: number) =>
		applyPage(async () => {
			layoutNotice = null;
			const outcome = await edits.corners(design.selectedIds, style, sizeMm);
			if (outcome?.skipped) notAll = layoutNotice = keep(() => t('notice.corners.skipped', { n: outcome.skipped }));
			// A shape that became a path has a new id; the selection goes along with it.
			return outcome && { select: [...outcome.rounded, ...outcome.paths] };
		});

	async function placeText(id: string | null, options: Record<string, unknown>) {
		await applyPage(async () => {
			if (id) {
				// Text is a path, but the engine keeps the source and draws it again.
				if (!(await edits.updateText(id, options)).ok) return null;
				delete pages.edited[id];
				return {};
			}
			if (!textAt) return null;
			const at = { x_mm: textAt.x, y_mm: textAt.y };
			const placed = await edits.draw({ type: 'text', ...at, ...options });
			if (!placed.ok) return null;
			// The typeface and the height stay for the next text; the words are used.
			pages.newText.text = '';
			// In hand at once, as a shape that was drawn.
			return { select: placed.ids };
		});
		// One text per click, as with the other shapes.
		if (!id && pages.open === null) tool = 'select';
	}

	async function splitSelection() {
		if (!canEdit || !hasSelection) return;
		layoutNotice = null;
		const outcome = await edits.split(design.selectedIds);
		if (!outcome) return;
		// The pieces are new elements; the old selection points at a path that has
		// been replaced by a group.
		design.select(null);
		await design.load();
		if (outcome.count) {
			design.selectMany(outcome.ids);
			layoutNotice = keep(() => t('notice.split.done', { n: outcome.count }));
		} else {
			notAll = layoutNotice = keep(() => t('notice.split.nothing'));
		}
	}

	/**
	 * Making an area out of the selection, or taking it away.
	 *
	 * Without a fill a shape only grids its outline — measured: 8 % of the area
	 * black instead of over 90 %. Hence this is a button of its own and not a side
	 * effect of "into the grid layer".
	 */
	async function setFill(filled: boolean) {
		if (!canEdit || !hasSelection) return;
		layoutNotice = null;
		const outcome = await edits.fill(design.selectedIds, filled);
		if (!outcome) return;
		await design.load();
		const count = filled ? outcome.filled : outcome.cleared;
		layoutNotice = keep(
			() =>
				t(filled ? 'notice.fill.filled' : 'notice.fill.cleared', { n: count }) +
				(outcome.skipped ? ` ${t('notice.fill.skipped', { n: outcome.skipped })}` : '')
		);
		if (outcome.skipped) notAll = layoutNotice;
	}

	/**
	 * Bridges (tabs) on the selection: small gaps left in the cut.
	 *
	 * Without them a part drops into the machine the moment the contour closes, and a
	 * dropped part shifts. The engine cuts the gaps itself once the two attributes are on
	 * the shape, so this only sets them — and says how many shapes got them, because a
	 * selection can hold a line, and a line carries none.
	 */
	async function setBridges(fields: { count?: number; length_mm?: number }) {
		if (!canEdit || !hasSelection) return;
		bridgeNotice = null;
		const outcome = await edits.setBridges(design.selectedIds, fields);
		if (!outcome) {
			// The refusal goes beside the field that caused it — a length that cannot work
			// is answered where the length is typed. It is taken *out* of the general
			// notice at the same time: the sentence has a better home here, and the same
			// fact twice on one screen is one fact too many.
			bridgeNotice = edits.error;
			edits.error = null;
			// Nothing changed on the shapes, so the panel's summary is the same object and its
			// fields would keep the refused numbers — a read-back of a state that is not
			// there. This tells the panel to fetch them from the shapes again.
			bridgeRevision += 1;
			return;
		}
		await design.load();
		bridgeNotice = keep(() =>
			t(outcome.skipped ? 'notice.bridges.doneSkipped' : 'notice.bridges.done', {
				n: outcome.bridged,
				count: outcome.count,
				length: i18n.number(outcome.length_mm),
				skipped: outcome.skipped
			})
		);
	}

	async function clearBridges() {
		if (!canEdit || !hasSelection) return;
		bridgeNotice = null;
		const outcome = await edits.clearBridges(design.selectedIds);
		if (!outcome) {
			bridgeNotice = edits.error;
			edits.error = null;
			bridgeRevision += 1;
			return;
		}
		await design.load();
		bridgeNotice = keep(() => t('notice.bridges.cleared', { n: outcome.cleared }));
	}

	/**
	 * Lock or unlock what is selected.
	 *
	 * The notice says what a lock means, because the shape looks the same afterwards
	 * apart from its handles: without a word, the first thing a user does is try to
	 * drag it and read a refusal instead.
	 */
	/**
	 * What *Remove duplicates* did, over the bed: with nothing selected the panel shows no
	 * notice, and the drawing looks the same before and after, so the number is all there is
	 * to see. It is about the design as it is now, so it goes when that changes, and *Undo*
	 * can never take back something else.
	 */
	let tidied = $state<{ text: string; undo: boolean; work?: string } | null>(null);
	$effect(() => {
		const work = design.design?.work;
		if (untrack(() => tidied) && work !== untrack(() => tidied?.work)) tidied = null;
	});

	passes(
		() => tidied,
		() => {
			tidied = null;
			landFocus();
		}
	);

	/** It does not ask first: undo brings every shape back in its layer, in one step. */
	async function removeDuplicates() {
		if (!canEdit) return;
		tidied = null;
		const ids = design.selectedIds.length ? design.selectedIds : undefined;
		const query = ids ? `?ids=${ids.map(encodeURIComponent).join(',')}` : '';
		const looked = await edits.send(`/api/design/duplicates${query}`, undefined, 'GET');
		if (!looked) return;
		const found: { stacks: number; skipped: number; groups: string[][] } = await looked.json();
		let removed = 0;
		if (found.stacks) {
			const answer = await edits.send('/api/design/duplicates/remove', { ids });
			if (!answer) return;
			const body = await answer.json();
			removed = body.removed;
			await design.load();
			// Select what stayed: it shows where the stacks were.
			const gone = new Set<string>(body.removed_ids ?? []);
			design.selectMany(found.groups.flat().filter((id) => !gone.has(id)));
		}
		const report = keep(() => {
			const said = removed
				? t('notice.duplicates.removed', { n: removed })
				: t(found.stacks ? 'duplicates.locked' : 'duplicates.none');
			return found.skipped ? `${said} ${t('duplicates.skipped', { n: found.skipped })}` : said;
		});
		tidied = {
			text: report,
			undo: removed > 0,
			work: design.design?.work
		};
		landFocus();
	}

	async function lockSelection(locked: boolean) {
		if (!canEdit || !hasSelection) return;
		layoutNotice = null;
		const ids = design.selectedIds;
		if (!(await edits.setLocked(ids, locked)).ok) return;
		await design.load();
		layoutNotice = keep(() =>
			t(locked ? 'notice.lock.locked' : 'notice.lock.unlocked', { n: ids.length })
		);
	}

	async function toALayer(kind: 'cut' | 'engrave' | 'raster') {
		if (!canEdit || !hasSelection) return;
		layoutNotice = null;
		const outcome = await edits.singleLayer(design.selectedIds, { kind });
		if (!outcome) return;
		await design.load();
		const layer = design.operations.find((o) => o.id === outcome.operation_id);
		const howMany = outcome.assigned || design.selectedIds.length;
		layoutNotice = keep(() => {
			const name =
				(layer && layerLabel(layer)) ??
				t(
					({
						cut: 'panel.kind.cut',
						engrave: 'panel.kind.engrave',
						raster: 'panel.kind.raster'
					} as const)[kind]
				);
			return t('notice.layer.assigned', {
				n: howMany,
				layer: t(outcome.created ? 'notice.layer.newLayer' : 'notice.layer.existing', { name }),
				removed: outcome.removed ? t('notice.layer.removedFrom', { n: outcome.removed }) : ''
			});
		});
	}

	async function tidyUp() {
		if (!canEdit) return;
		layoutNotice = null;
		const outcome = await edits.prune();
		if (!outcome) return;
		void design.load();
		layoutNotice = keep(() =>
			outcome.removed ? t('notice.prune.done', { n: outcome.removed }) : t('notice.prune.none')
		);
	}

	async function arrange(action: string) {
		// 'rescue' works on the whole design; the rest on the selection.
		if (!canEdit || (!hasSelection && action !== 'rescue')) return;
		const ids = design.selectedIds;
		if (action === 'offset') {
			openPage('offset');
			return;
		}
		if (action === 'rescue') {
			// Putting everything on the bed, including what you cannot point at because
			// it is off screen.
			tidied = null;
			const answer = await edits.send('/api/design/nest', {
				ids: design.elements.filter((e) => !e.hidden).map((e) => e.id),
				margin_mm: 5,
				onto_the_bed: true
			});
			await design.load();
			// Too large as one piece: the parts lie elsewhere now, and that is not what was drawn.
			if (answer && (await answer.json()).apart)
				tidied = { text: keep(() => t('notice.rescue.apart')), undo: true, work: design.design?.work };
			return;
		}
		if (action === 'nest') {
			await edits.send('/api/design/nest', { ids, margin_mm: 3 });
			await design.load();
			return;
		}
		if (action === 'simplify') {
			if ((await edits.simplify(ids)).ok) await design.load();
			return;
		}
		if (action === 'hatch' || action === 'wobble') {
			layoutNotice = null;
			const layer = (await edits.effect(ids, action))?.layer;
			if (!layer) return;
			await design.load();
			layoutNotice = keep(() =>
				t(action === 'hatch' ? 'notice.effect.hatch' : 'notice.effect.wobble', {
					layer: layerLabel(layer),
					speed: i18n.number(layer.speed_mm_s),
					power: i18n.number(layer.power_percent)
				})
			);
			burnsAt = { notice: layoutNotice, about: aboutNow() };
			return;
		}
		const result =
			action === 'group'
				? await edits.group(ids)
				: action === 'ungroup'
					? await edits.ungroup(ids)
					: action === 'mirror-h'
						? await edits.mirror(ids, 'horizontal')
						: action === 'mirror-v'
							? await edits.mirror(ids, 'vertical')
							: ['union', 'difference', 'intersection', 'xor'].includes(action)
								? await edits.boolean(ids, action)
								: await edits.align(ids, action);
		if (result.ok) {
			// A boolean operation produces a new path; the old selection no longer exists.
			if (action === 'ungroup' || ['union', 'difference', 'intersection', 'xor'].includes(action))
				design.select(null);
			await design.load();
		}
	}

	async function rotate(angleDeg: number) {
		if (!hasSelection || !canEdit) return;
		await edits.rotate(design.selectedIds, angleDeg);
		await design.load();
	}

	async function assign(operationId: string, assigned: boolean) {
		if (!hasSelection || !canEdit) return;
		const result = assigned
			? await edits.assign(design.selectedIds, operationId)
			: await edits.unassign(design.selectedIds, operationId);
		if (result.ok) await design.load();
	}
	// The tab is in the URL, so that the back button and a bookmark work. Local state
	// is the source of truth, the URL follows. The other way round does not work:
	// replaceState does not make $page.url reactive, which left the panel on the old
	// tab while the URL did follow along.
	let tab = $state<'design' | 'layers' | 'job'>('job');

	function selectTab(next: 'design' | 'layers' | 'job') {
		pages.close();
		tab = next;
		// Under the bed the tabs stay in sight when the panel is folded away.
		if (screen.panelBelow) panelOpen = true;
		syncUrl();
	}

	/**
	 * A page in the panel, in place of what the tab shows: a value to try out on the
	 * selection, or a setting of the sheet or the app. Whatever closes it leaves the design
	 * alone; only its own main button does not.
	 */
	const pages = new PanelPages();
	/** Where it was opened from, to go back to: the tab, the fold of the panel, the focus. */
	let pageFrom: { tab: typeof tab; panelOpen: boolean; focus: HTMLElement | null } | null = null;
	/** The strip under the bed is not there on the Burn tab. It stays as it is while a page is
	 *  open: the bed would change size under the picture. */
	let quietPalette = $state(true);
	$effect(() => {
		if (pages.open === null) quietPalette = tab === 'job';
	});

	/** Pages about the sheet or the app: about no selection, so they stay in the tab you are in. */
	const ABOUT_NO_SHAPE: PageId[] = ['material', 'sheet', 'notifications'];
	/** The material was opened from the settings of the sheet, and goes back there. */
	let backToSheet = false;

	/** Open and in sight: with the panel folded in, a press on its button brings it back. */
	const inSight = (id: PageId) => pages.open === id && (panelOpen || !tablet);

	function openPage(id: PageId) {
		if (pages.open === id && ABOUT_NO_SHAPE.includes(id)) {
			panelOpen = true;
			return;
		}
		backToSheet = id === 'material' && pages.open === 'sheet';
		if (pages.open === null)
			pageFrom = { tab, panelOpen, focus: document.activeElement as HTMLElement | null };
		if (!ABOUT_NO_SHAPE.includes(id)) tab = 'design';
		if (id !== 'text') textAt = null;
		panelOpen = true;
		pages.show(id);
		syncUrl();
	}

	/** The settings of the material on this sheet, on every layer; one undo takes it off. */
	async function useMaterial() {
		await edits.send('/api/design/use-material');
		await Promise.all([design.load(), library.load()]);
	}
	// The strip under the bed says what a new layer gets, and that hangs off the material.
	$effect(() => {
		void [sheets.active?.id, sheets.active?.material_id, sheets.active?.thickness_mm, library.presets];
		untrack(() => void design.loadPalette());
	});

	/** Cancel, the arrow, Escape, and the last step of *Apply*. */
	function closePage() {
		const from = pageFrom;
		const inside = Boolean(document.activeElement?.closest('.page'));
		pages.close();
		pageFrom = null;
		if (!from) return;
		tab = from.tab;
		panelOpen = from.panelOpen;
		syncUrl();
		// The focus only when it was in the page: somebody may be at work on the bed.
		void tick().then(() => {
			const at = document.activeElement;
			if (!inside && at !== document.body) return;
			for (const one of [from.focus, document.getElementById(`paneltab-${tab}`)])
				if (one && one !== document.body && one.checkVisibility()) {
					one.focus();
					if (document.activeElement === one) return;
				}
		});
	}

	// Another tool is another task.
	let toolBefore: Tool = 'select';
	$effect(() => {
		const now = tool;
		untrack(() => {
			if (now !== toolBefore && pages.open !== null) closePage();
			toolBefore = now;
		});
	});

	/** The page for the text that is selected. */
	function editText(id: string | null) {
		if (id) design.select(id);
		textAt = null;
		openPage('text');
	}

	/** The panel's three tabs, in order. One list for the buttons and for the keys. */
	let TABS = $derived<{ id: 'design' | 'layers' | 'job'; label: string }[]>([
		{ id: 'design', label: t('tabs.edit') },
		{ id: 'layers', label: t('tabs.layers') },
		{ id: 'job', label: t('tabs.job') }
	]);
	/**
	 * The tabs pattern: one tab stop for the row, the arrows walk it and choose as they
	 * go, Home and End jump to the ends. Tab then goes on into the panel itself. Three
	 * buttons that were each a stop of their own put three presses between the keyboard
	 * and the first field of the panel.
	 */
	function tabKeys(event: KeyboardEvent) {
		const at = TABS.findIndex((item) => item.id === tab);
		const to =
			event.key === 'ArrowRight'
				? (at + 1) % TABS.length
				: event.key === 'ArrowLeft'
					? (at - 1 + TABS.length) % TABS.length
					: event.key === 'Home'
						? 0
						: event.key === 'End'
							? TABS.length - 1
							: -1;
		if (to < 0) return;
		event.preventDefault();
		selectTab(TABS[to].id);
		document.getElementById(`paneltab-${TABS[to].id}`)?.focus();
	}

	function syncUrl() {
		const url = new URL(window.location.href);
		url.searchParams.set('tab', tab);
		if (design.selectedIds.length) url.searchParams.set('select', design.selectedIds.join(','));
		else url.searchParams.delete('select');
		replaceState(url, {});
	}

	let preflight = $state(false);

	let device = $derived(status.device);
	// Do not call it `state`: `$state` would then be read as a store reference.
	let machine = $derived(machineState(device, status.connected));
	/**
	 * The job's phase, from the same function the Job panel uses.
	 *
	 * Before this the top bar read the machine state (`machine === 'busy'`) and the
	 * panel read `job.running`. For a job that has been spooled but not yet picked up
	 * those two disagree, and then one button disables what the other offers — measured
	 * with a machine that does not answer: the bar disabled starting, the panel left it
	 * on. One function, one answer.
	 */
	let phase = $derived(jobPhase(device, status.activeJob, design.burnsNothing));
	let workUnderWay = $derived(jobBusy(phase));

	onMount(() => {
		status.connect();
		control.refreshCapabilities();
		camera.load();
		// Which cameras there are, so a second one can be chosen rather than guessed at.
		camera.loadList();
		sheets.load();
		library.load();
		// The list a series burns from. Fetched here and not only by its own window,
		// because two surfaces outside it read it the moment somebody right-clicks: the
		// Insert-column rows in the menu and the read-back line under a text in the
		// panel. Without this the menu would say "no list is attached" while one is,
		// which is the one thing a greyed row may never do.
		series.load();
		leesKlembord();
		if (window.innerWidth < 850 && !screen.panelBelow) panelOpen = false;
		const wantedTab = $page.url.searchParams.get('tab');
		if (wantedTab === 'design' || wantedTab === 'layers') tab = wantedTab;
		design.load().then(async () => {
			const wanted = $page.url.searchParams.get('select');
			if (wanted) {
				// Only what is still there. A bookmark or a reload can name a shape that
				// has since been deleted, and a selection of a shape that does not exist
				// is worse than none: the action bar counts one, the panel shows nothing,
				// and the right-click menu comes up empty.
				const here = new Set(design.elements.map((element) => element.id));
				const ids = wanted.split(',').filter((id) => here.has(id));
				// selectMany, not select() followed by toggle(): the first call expands a
				// group member to the whole group, so the toggle then found every member
				// already inside and took them all away again. Measured on a group of
				// two: two shapes selected before the reload, none after.
				design.selectMany(ids);
			}
		});
		// Only hook up after mount: replaceState before the router is ready breaks the
		// render. So the URL follows the action, not an effect.
		design.onSelect = () => {
			syncUrl();
			loadImageState();
		};
		// The available actions depend on the active device, so fetch them again as soon
		// as the user switches machine in MeerK40t.
		const poll = setInterval(() => control.refreshCapabilities(), 10_000);
		// The permission can change behind our back: anybody resetting it in the
		// browser's site settings does not expect to have to reload afterwards.
		const reread = () => notifications.read();
		window.addEventListener('focus', reread);
		document.addEventListener('visibilitychange', reread);
		return () => {
			clearInterval(poll);
			window.removeEventListener('focus', reread);
			document.removeEventListener('visibilitychange', reread);
			status.close();
		};
	});

	// The engine signals that the element tree has changed; only then fetch again. The
	// store swallows bursts itself, so one signal per change is fine.
	$effect(() => {
		const latest = status.events[0];
		if (latest && isDesignSignal(latest.code)) design.load();
	});

	// Alarm signals from the engine (`pipe;usb_status`) and the two-second snapshot:
	// two separate sources, so two separate effects.
	$effect(() => {
		const latest = status.events[0];
		if (latest) watchdog.signal(latest);
	});
	$effect(() => {
		watchdog.status(status.device, status.connected);
	});
	// And the burn screen, which opens by itself on a tablet: that is the one beside the laser.
	$effect(() => {
		const { snapshot, connected } = status;
		const seen = status.device;
		untrack(() =>
			burnScreen.follow(
				seen,
				snapshot?.burn ?? null,
				connected,
				screen.besideLaser,
				snapshot?.burn_asks ?? null
			)
		);
	});
	// The same socket carries the state of a running tile series; the top bar, the
	// canvas and the Job panel all read this one source.
	$effect(() => {
		tiling.adopt(status.snapshot?.tiling ?? null);
	});
	// And the series, from the same socket and for the same reason: the run block in
	// the Job panel, the context panel's read-back line and this page all have to say
	// the same thing about which row is next. The rows themselves never ride here —
	// `series.load()` in `onMount` brings those once.
	$effect(() => {
		series.adopt(status.snapshot?.series ?? null);
	});
	/**
	 * Fetching the division, and again as soon as something about it changes.
	 *
	 * The division is computed on the server and never stored, so it has to be
	 * requested here — and that happened nowhere. Consequence: `tiling.layout` stayed
	 * empty, and then the canvas draws no seams, no marks and no dimmed tiles, and the
	 * panel does not know how far the board has to shift. Everything was right, only
	 * nothing ever came in.
	 *
	 * It hangs off the number of elements, the active sheet and the state of the
	 * series: those are exactly the three things that can move the division.
	 */
	$effect(() => {
		void design.elements.length;
		void sheets.active?.id;
		void tiling.run?.current;
		// Only fetch when tiling can actually apply: a board bigger than the bed, or a
		// series that is already running. Without that brake a request goes out on every
		// change in the design that almost always 409s.
		const sheet = sheets.active;
		const bed = device?.bed;
		const tooBig =
			Boolean(sheet && bed) &&
			(sheet!.width_mm > (bed!.width_mm ?? 0) || sheet!.height_mm > (bed!.height_mm ?? 0));
		if (tooBig || tiling.run) tiling.load();
	});

	// ─── Klembord, menu's en sneltoetsen ──────────────────────────────────────
	//
	// Everything below hangs off one list: `$lib/actions.ts`. The action bar above
	// the canvas, the context menu and the keyboard read the same names, the same
	// shortcuts and the same reasons-why-not out of it. That is the whole point: before
	// this every action lived in exactly one place, and so there was no second place
	// where it could be called the same thing.

	/** How many shapes are on the clipboard; the menu has to know whether paste is
	    possible. */
	let clipboard = $state(0);
	async function leesKlembord() {
		const response = await fetch('/api/design/clipboard');
		if (response.ok) clipboard = (await response.json()).count ?? 0;
	}

	async function klembordActie(wat: 'copy' | 'cut', ids: string[]) {
		if (!ids.length || !canEdit) return;
		const response = await edits.send(`/api/design/clipboard/${wat}`, { ids });
		if (!response) return;
		clipboard = (await response.json()).count ?? 0;
		if (wat === 'cut') {
			design.select(null);
			await design.load();
		}
	}

	async function plakken(point?: { x: number; y: number }) {
		if (!canEdit || !clipboard) return;
		const response = await edits.send('/api/design/clipboard/paste', {
			x_mm: point?.x ?? null,
			y_mm: point?.y ?? null
		});
		if (!response) return;
		const outcome = await response.json().catch(() => null);
		await design.load();
		if (outcome?.ids?.length) design.selectMany(outcome.ids);
	}

	/** The handle through which the canvas's zoom states can be operated from here. */
	let canvasControl = $state<{
		zoom: (what: 'all' | 'selection' | 'bed' | 'hundred') => void;
		step: (factor: number) => void;
		snap: () => void;
		layerNumbers: () => void;
		asMaterial: () => void;
		node: (verb: 'add' | 'remove' | 'curve' | 'corner') => void;
		penBack: () => void;
		state: () => {
			snap: boolean;
			layerNumbers: boolean;
			asMaterial: boolean;
			penDrawing: boolean;
			nodeIndex: number;
			nodeCount: number;
			nodeClosed: boolean;
			nodeKind: 'line' | 'quad' | 'cubic' | 'arc' | null;
		};
	} | null>(null);

	/** What the last bridge action has to report — beside the field, not at the top. */
	let bridgeNotice = $state<string | null>(null);
	/** Bumped on a refusal, so the panel's two fields go back to what the shapes carry. */
	let bridgeRevision = $state(0);
	// The note belongs to the shapes it was about. Without this the refusal from a rectangle
	// stayed on screen under a line that had just been selected — measured, and it read as if
	// the line had been refused for the wrong reason.
	$effect(() => {
		design.selectedIds;
		untrack(() => (bridgeNotice = null));
	});

	/**
	 * The cut-path window (gap S1).
	 *
	 * State here and not in the panel: it is opened from two places — the pre-flight
	 * and the canvas menu — and a window that two surfaces can open has to be owned
	 * by the page above both of them.
	 */
	let cutPathOpen = $state(false);

	/** Which menu is open, and where. */
	let menu = $state<{ label: string; list: MenuList; x: number; y: number } | null>(null);
	/** Where the bed was clicked — "paste here" promises that place. */
	let menuPoint = $state<{ x: number; y: number } | null>(null);
	/**
	 * The shapes under the right-click that opened the menu, topmost first.
	 *
	 * The canvas knows this — it asks the browser what is under the pointer — and
	 * hands it over, because the menu is built here. Emptied when the menu closes, so
	 * a later menu cannot show yesterday's pile.
	 */
	let underPointer = $state<string[]>([]);
	/** Where you are in a pile of shapes after an Alt+click; the action bar says it. */
	let deeper = $state<{ index: number; total: number } | null>(null);

	/**
	 * Put a column of the list into the selected text.
	 *
	 * Appended and never replacing: a tag normally reads "No. {serial}", so what is
	 * already there is the half somebody typed. It goes out through the ordinary text
	 * route, which is what re-renders the path and what refuses a bracket that does not
	 * close — one road in, so this menu cannot make a text the text field would refuse.
	 */
	async function insertColumn(column: string) {
		const id = design.selectedId;
		// No name to insert. The row is greyed in that state and carries no shortcut, so
		// this is the belt to that brace rather than a case anybody can reach.
		if (!id || !column.trim()) return;
		const was = design.elements.find((element) => element.id === id)?.text?.text ?? '';
		if ((await edits.updateText(id, { text: `${was}{${column}}` })).ok) {
			await design.load();
			// The list has to be asked again, because what a placeholder renders is
			// computed for the row the bed shows and this text has a placeholder it did
			// not have a moment ago. Without it the panel's read-back line would quote
			// the run instead of the name.
			await series.load();
		}
	}

	/**
	 * "Burn only once" on the selection, or on every plate of the series again.
	 *
	 * One request per shape, because that is what the route takes: the mark is about a
	 * jig frame or the pockets the pieces sit in, and those are a handful of shapes.
	 */
	async function setBurnOnce(once: boolean) {
		const ids = design.selectedIds;
		if (!ids.length) return;
		for (const id of ids) {
			const path = `/api/design/elements/${encodeURIComponent(id)}/once`;
			if (!(await edits.send(path, { once }))) break;
		}
		await design.load();
	}

	let handlers: Handlers = {
		cut: () => klembordActie('cut', design.selectedIds),
		copy: () => klembordActie('copy', design.selectedIds),
		paste: (at) => plakken(at),
		duplicate: duplicateSelection,
		remove: removeSelection,
		selectAll: () =>
			design.selectMany(design.elements.filter((el) => !el.hidden).map((el) => el.id)),
		clearSelection: () => design.select(null),
		arrange: (mode) => arrange(mode),
		rotate: (degrees) => rotate(degrees),
		split: splitSelection,
		fill: (on) => setFill(on),
		corners: () => openPage('corners'),
		stencil: () => openPage('stencil'),
		// `DEFAULT_BRIDGES` and not the two numbers again: the panel's switch offers the same
		// default, and the menu label names it ("Add bridges (4 × 2 mm)"). Written twice they
		// drift, and then the row promises one thing and does another.
		bridges: (on) =>
			on
				? setBridges({
						count: DEFAULT_BRIDGES.count,
						length_mm: DEFAULT_BRIDGES.lengthMm
					})
				: clearBridges(),
		onlyLayer: (kind) => toALayer(kind),
		assignLayer: (id, inside) => assign(id, inside),
		toSheet: async (id) => {
			if (await sheets.move(design.selectedIds, id)) {
				design.select(null);
				await design.load();
			}
		},
		editText: () => editText(null),
		insertColumn: (column) => insertColumn(column),
		burnOnce: (once) => setBurnOnce(once),
		series: () => (seriesOpen = true),
		// The other four workspaces, so the menu has the same doors the rail has.
		library: () => (libraryOpen = true),
		testGrid: makeGrid,
		controller: () => (controllerOpen = true),
		generators: () => (generatorsOpen = true),
		clipart: () => (clipartOpen = true),
		crop: () => (cropping = true),
		uncrop: async () => {
			const id = design.selectedId;
			if (!id) return;
			await edits.send(`/api/design/elements/${encodeURIComponent(id)}/crop`, undefined, 'DELETE');
			await design.load();
			await loadImageState();
		},
		vectorise: async () => {
			const id = design.selectedId;
			if (!id) return;
			await edits.send(`/api/design/elements/${encodeURIComponent(id)}/vectorise`, {
				method: 'vectrace'
			});
			await design.load();
		},
		undo: () => history('undo'),
		redo: () => history('redo'),
		zoom: (what) => canvasControl?.zoom(what),
		snap: () => canvasControl?.snap(),
		layerNumbers: () => canvasControl?.layerNumbers(),
		asMaterial: () => canvasControl?.asMaterial(),
		rescue: () => arrange('rescue'),
		cutPath: () => (cutPathOpen = true),
		selectOne: (id) => design.select(id),
		setLocked: (locked) => lockSelection(locked),
		duplicates: () => removeDuplicates(),
		// The project verbs; the rows and their order are `projectMenu` in `actions.ts`.
		newProject,
		openProjects: () => (projectsOpen = true),
		saveProject,
		saveProjectAs,
		openVersions: () => (versionsOpen = true),
		downloadProject: () =>
			saveFile('/api/project/export.openkerf', `${projects.current?.name ?? 'project'}.openkerf`),
		addDesign: () => addInput?.click(),
		// The sheet as SVG — MeerK40t's own writer, so the layers come back on reload.
		exportSheet: () => saveFile('/api/design/export.svg', 'design.svg')
	};

	/**
	 * One shape as a line of text: what it is, and how big.
	 *
	 * For the list of what lies under the pointer. The name alone is not enough
	 * there — two rectangles on top of each other both read "Rectangle" — and the
	 * measure is what you can see on the bed, so it is the quickest way to tell which
	 * of the two you mean.
	 */
	function shapeLine(element: DesignElement, index: number): string {
		const perMm = design.design?.units_per_mm ?? 1;
		const box = element.bounds;
		if (!box) return `${index}. ${elementName(element)}`;
		return t('canvas.under.item', {
			index,
			name: elementName(element),
			// No forced decimal: "60 × 60 mm" fits on one line of the menu where
			// "60.0 × 60.0 mm" wraps, and a tenth only shows when there is one.
			width: i18n.number((box[2] - box[0]) / perMm),
			height: i18n.number((box[3] - box[1]) / perMm)
		});
	}

	/** The state in which an action is or is not possible. */
	/** The bridges on the selection; the menu row, the shortcut and the panel all read it. */
	let bridgeState = $derived(bridgeSummary(design.elements.filter((e) => design.isSelected(e.id))));

	/** Can the active machine's controller be read: a Ruida, and on the line? */
	let controllerGate = $derived({
		ruida: Boolean(control.capabilities?.controller?.files),
		connected: device?.connection?.state === 'connected'
	});

	let actionContext = $derived.by<ActionContext>(() => {
		const chosen = design.elements.filter((e) => design.isSelected(e.id));
		const image = chosen.length === 1 && Boolean(chosen[0]?.image);
		const state = canvasControl?.state();
		return {
			count: chosen.length,
			inGroup: chosen.some((e) => Boolean(e.group_id)),
			lockedCount: chosen.filter((e) => e.locked).length,
			isImage: image,
			isText: chosen.length === 1 && chosen[0]?.text !== null,
			isCropped: image && Boolean(imageState?.cropped),
			filled: chosen.length > 0 && chosen.every((e) => Boolean(e.fill)),
			bridges: { carries: bridgeState.carries, has: bridgeState.has },
			clipboard: clipboard,
			busy: edits.busy,
			may: canEdit,
			// No server outranks no token: with the engine gone nothing arrives, whatever
			// the token says. `writeRefusal` puts them in that order.
			offline: !connection.online,
			layers: drawnLayers(design.operations).map((op, index) => ({
				id: op.id,
				// The number the panel's chip carries, from the same list it counts over.
				number: index + 1,
				label: layerLabel(op),
				inside: design.selectedIds.every((id) => op.element_ids.includes(id))
			})),
			sheets: sheets.sheets
				.filter((sheet) => !sheet.active)
				.map((sheet) => ({ id: sheet.id, name: sheet.name })),
			splittable: {
				shapes: chosen.filter((e) => (e.subpaths ?? 1) > 1).length,
				pieces: chosen.reduce((n, e) => n + ((e.subpaths ?? 1) > 1 ? (e.subpaths ?? 1) : 0), 0)
			},
			snap: state?.snap ?? true,
			layerNumbers: state?.layerNumbers ?? true,
			asMaterial: state?.asMaterial ?? true,
			material: sheetMaterial !== null,
			empty: design.isEmpty,
			project: Boolean(projects.current?.saved_at),
			// By name, in the order they lie: the top one first. With the measure behind
			// it, because a pile is usually two shapes of the same kind — a list that
			// says "Rectangle" twice is no choice at all.
			under: underPointer
				.map((id) => design.elements.find((e) => e.id === id))
				.filter((e): e is NonNullable<typeof e> => Boolean(e))
				.map((e, index) => ({
					id: e.id,
					label: shapeLine(e, index + 1),
					selected: design.isSelected(e.id)
				})),
			// The columns of the list a series burns from, so the menu can offer to put one
			// into a text. Empty when nothing is attached, and the row then says so.
			columns: series.state?.attached ? series.state.columns : [],
			// `mkonce` rides every snapshot (`design.py`), but the shared element type in
			// `$lib/design.svelte` does not name it yet and that file belongs to another
			// surface this round. One narrow read, so the row knows which of its two
			// wordings to show; the cast goes when the type grows.
			once:
				chosen.length > 0 &&
				chosen.every((e) => Boolean((e as { once?: boolean }).once)),
			controller: controllerGate
		};
	});

	let projectMenu = $derived.by<MenuList>(() => projectRows(actionContext, handlers));

	/**
	 * The menu row for this key combination, if there is one and it is refused.
	 *
	 * The rows carry the reason a verb cannot be done now, and the keyboard has to obey the
	 * same reason as the menu — otherwise the key posts a request the row already knows will
	 * be refused, and the answer is a 409 in the console instead of a sentence.
	 */
	function refusedRow(combo: string): Action | undefined {
		const label = keyLabel(combo);
		if (!label) return undefined;
		// Both surfaces, because both carry rows with a reason. Alt+P opened the cut path
		// on an empty bed while the canvas-menu row beside it was disabled with "Nothing
		// is on the bed" — measured; the same held for zoom-all and zoom-selection. The
		// point of `off` is that one table governs the menu, the action bar and the
		// keyboard, and searching one menu made that untrue for the other.
		return [
			...objectMenu(actionContext, handlers),
			...canvasMenu(actionContext, handlers, menuPoint)
		]
			.flatMap((group) => group.items)
			.find(
				(item): item is Action =>
					typeof item !== 'string' &&
					!('items' in item) &&
					item.key === label &&
					Boolean(item.off)
			);
	}

	function openObjectMenu(event: MouseEvent, under: string[] = []) {
		menuPoint = null;
		underPointer = under;
		menu = {
			label: t('panel.selection'),
			list: objectMenu(actionContext, handlers),
			x: event.clientX,
			y: event.clientY
		};
	}

	/**
	 * The node the canvas has in hand — for the menu on it and for its shortcuts.
	 *
	 * The state lives in the canvas (that is where the points are drawn and dragged) and
	 * the table of verbs lives in `actions.ts`; this is the one place the two meet, so the
	 * menu row and the key can never mean different things.
	 */
	function nodeContext(): NodeContext {
		const state = canvasControl?.state();
		return {
			index: state?.nodeIndex ?? -1,
			count: state?.nodeCount ?? 0,
			closed: state?.nodeClosed ?? false,
			kind: state?.nodeKind ?? null,
			busy: edits.busy,
			may: canEdit
		};
	}

	const nodeHandlers: NodeHandlers = {
		addNode: () => canvasControl?.node('add'),
		removeNode: () => canvasControl?.node('remove'),
		setKind: (kind) => canvasControl?.node(kind === 'line' ? 'corner' : 'curve')
	};

	function openNodeMenu(event: MouseEvent) {
		menuPoint = null;
		underPointer = [];
		menu = {
			// Made where it is shown, so that a menu that is open follows the language.
			get label() {
				return t('menu.point');
			},
			get list() {
				return nodeMenu(nodeContext(), nodeHandlers);
			},
			x: event.clientX,
			y: event.clientY
		};
	}

	function openCanvasMenu(event: MouseEvent, point: { x: number; y: number }) {
		menuPoint = point;
		underPointer = [];
		menu = {
			label: t('menu.bed'),
			list: canvasMenu(actionContext, handlers, point),
			x: event.clientX,
			y: event.clientY
		};
	}

	/**
	 * Eén tabel, één afhandelaar.
	 *
	 * Before this the shortcuts lived in two places — here and in `Canvas` — and the
	 * keys every desktop app has were missing: ⌘Z did nothing, ⌘C and ⌘V did not exist,
	 * nor did ⌘G. What can and cannot be intercepted in a browser is explained at
	 * `KEYS`.
	 */
	function sneltoets(event: KeyboardEvent) {
		if (menu) return; // the menu handles its own keys
		const combo = comboOf(event);
		// ⌘S and ⌘⇧S have to win even with a text field focused — a name field in the
		// Save-as window, say, or a text shape being edited. Measured without this:
		// typing in a field and pressing ⌘S ran the browser's own Save Page, because
		// the field bail-out just below returns before any shortcut is even looked
		// at. Every other shortcut is safe to leave to the browser from a field, so
		// only these two jump the queue.
		if (combo === KEYS.save || combo === KEYS.saveAs) {
			event.preventDefault();
			if (writeRefusal(actionContext)) return;
			if (combo === KEYS.save) handlers.saveProject();
			else handlers.saveProjectAs();
			return;
		}
		// Under a window the drawing is out of reach: Backspace deleted the shape behind it.
		if (document.documentElement.dataset.modal) return;
		const target = event.target as HTMLElement | null;
		if (target?.closest('input, textarea, select, [contenteditable="true"]')) return;
		// Under the burn screen as well; Stop and Pause have their keys in the top bar.
		if (burnScreen.open) {
			if (combo === 'escape') burnScreen.close();
			return;
		}
		// On a page of the panel the work is there. Measured: a material typed, Enter, and
		// Backspace once more took the selected shape off the bed.
		if ((event.key === 'Backspace' || event.key === 'Delete') && target?.closest('.page')) return;
		const canvas = canvasControl?.state();

		// While the pen is drawing, Escape and Backspace are its: they stop the line and
		// take back the last point. Deleting the shape that happens to be selected is never
		// what was meant, and it is what used to happen.
		if (canvas?.penDrawing && (combo === 'escape' || combo === KEYS.delete)) return;

		// Same for the node tool with a node in hand. Run it through the menu rows, so the
		// key and the row cannot disagree about whether it is allowed: a row that says
		// "a line needs two nodes" must not be reachable by keyboard either.
		if (tool === 'nodes' && (canvas?.nodeIndex ?? -1) >= 0) {
			const rows = nodeMenu(nodeContext(), nodeHandlers)
				.flatMap((group) => group.items)
				.filter((item): item is Action => typeof item !== 'string' && !('items' in item));
			const row = rows.find((r) => r.key && r.key === keyLabel(combo));
			if (row) {
				event.preventDefault();
				if (!row.off) row.run();
				return;
			}
		}

		if (combo === 'escape') {
			// One thing at a time: the page first, and what is selected stays selected.
			if (pages.open !== null) closePage();
			else design.select(null);
			return;
		}

		const run: Record<string, () => void> = {
			[KEYS.undo]: handlers.undo,
			[KEYS.redo]: handlers.redo,
			[KEYS.cut]: handlers.cut,
			[KEYS.copy]: handlers.copy,
			[KEYS.paste]: () => handlers.paste(),
			[KEYS.duplicate]: handlers.duplicate,
			// ⌘L reads the current state, so the same key locks and unlocks.
			[KEYS.lock]: () => handlers.setLocked(actionContext.lockedCount !== actionContext.count),
			[KEYS.delete]: handlers.remove,
			[KEYS.selectAll]: handlers.selectAll,
			[KEYS.group]: () => handlers.arrange('group'),
			[KEYS.ungroup]: () => handlers.arrange('ungroup'),
			[KEYS.ungroupAlt]: () => handlers.arrange('ungroup'),
			[KEYS.bridges]: () => handlers.bridges(!bridgeState.has),
			[KEYS.mirrorH]: () => handlers.arrange('mirror-h'),
			[KEYS.mirrorV]: () => handlers.arrange('mirror-v'),
			[KEYS.rotateLeft]: () => handlers.rotate(-90),
			[KEYS.rotateRight]: () => handlers.rotate(90),
			[KEYS.zoomHundred]: () => handlers.zoom('hundred'),
			[KEYS.zoomSelection]: () => handlers.zoom('selection'),
			[KEYS.zoomAll]: () => handlers.zoom('all'),
			[KEYS.zoomBed]: () => handlers.zoom('bed'),
			[KEYS.zoomAllOld]: () => handlers.zoom('all'),
			[KEYS.zoomSelectionOld]: () => handlers.zoom('selection'),
			[KEYS.zoomSelectionLightburn]: () => handlers.zoom('selection'),
			[KEYS.cutPath]: handlers.cutPath,
			[KEYS.zoomIn]: () => canvasControl?.step(1.25),
			[KEYS.zoomOut]: () => canvasControl?.step(1 / 1.25),
			// `refusedRow` below only searches the object and canvas menus, so this carries
			// its own refusal, the one the row itself has. Save and Save a copy… are
			// handled above, before the field bail-out.
			[KEYS.open]: () => {
				if (!writeRefusal(actionContext)) handlers.openProjects();
			}
		};
		const action = run[combo];
		if (action) {
			event.preventDefault();
			// A row that says why something cannot be done now must not be reachable by
			// keyboard either — the same rule the node tool follows above. Measured before
			// this with a line selected: ⌘⇧B posted /api/design/bridges anyway, came back 409
			// with a console error, while the menu row beside it was greyed out and said "A
			// line, text or an image carries no bridges". Only a row that is *explicitly* off
			// stops the key, so no shortcut that worked before stops working — and it is
			// both menus that are searched (see `refusedRow`), because the reasons live on
			// the canvas menu too.
			if (refusedRow(combo)) return;
			action();
			return;
		}

		// The arrows move 0.1 mm; with shift 1 mm (an accessibility requirement).
		const step = event.shiftKey ? 1 : 0.1;
		const moves: Record<string, [number, number]> = {
			ArrowLeft: [-step, 0],
			ArrowRight: [step, 0],
			ArrowUp: [0, -step],
			ArrowDown: [0, step]
		};
		const move = moves[event.key];
		if (move && hasSelection && canEdit) {
			event.preventDefault();
			nudge(move[0], move[1]);
		}
	}

	// The reason that applies, in the order in which each can be lifted.
	const frameOff = $derived(
		control.needsToken
			? t('job.blocked.token')
			: !control.capabilities?.motion?.move
				? t('topbar.frame.cannot')
				: headIsHeld(device, status.activeJob)
					? t('job.blocked.duringJob')
					: (design.elements?.length ?? 0) === 0
						? t('reason.bedEmpty')
						: undefined
	);
	const pauseOff = $derived(
		control.capabilities?.actions?.pause === false
			? t('transport.pause.unsupported')
			: control.needsToken
				? t('job.blocked.token')
				: jobBusy(phase)
					? undefined
					: t('transport.pause.nothing')
	);

	// Closing the tab loses nothing, except when writing fails. The words are the browser's.
	$effect(() => {
		if (!projects.failed) return;
		const warn = (e: BeforeUnloadEvent) => {
			e.preventDefault();
			e.returnValue = t('keeping.leave');
		};
		window.addEventListener('beforeunload', warn);
		return () => window.removeEventListener('beforeunload', warn);
	});
</script>

{#snippet materialStart()}
	{#if canEdit && sheets.active}
		<MaterialStart {sheets} {library} sheet={sheets.active} onOpen={() => openPage('material')} />
	{/if}
{/snippet}

<svelte:window bind:innerWidth={width} onkeydown={sneltoets} />

<AlarmCard watchdog={watchdog} />
<TopBar
	{device}
	state={machine}
	canStop={transportAllowed('stop', { able: control.capabilities?.actions, phase, blocked: control.needsToken })}
	stopArmed={workUnderWay}
	mayLeave={mayLeaveWorkArea(phase)}
	canEdit={canEdit && design.preview === null}
	{narrow}
	canPause={transportAllowed('pause', { able: control.capabilities?.actions, phase, blocked: control.needsToken })}
	canResume={transportAllowed('resume', { able: control.capabilities?.actions, phase, blocked: control.needsToken })}
	paused={phase === 'paused'}
	onPause={() => control.pause()}
	onResume={() => control.resume()}
	onStop={() => control.stop()}
	material={sheetMaterial}
	thicknessMm={sheets.active?.thickness_mm ?? null}
	onOpenMaterial={() => openPage('material')}
	designLoaded={design.loaded}
	{frameOff}
	{pauseOff}
	onFrame={() => {
		// No dialog: this is a check movement, not an irreversible step. Through the
		// controller, so that a complaining machine gets on screen.
		control.frame();
	}}
	{projects}
	mayName={canEdit}
	{projectMenu}
	onTablet={control.capabilities?.lets_in ? () => (tabletOpen = true) : undefined}
/>
<!-- *From this computer…*: a project file, or a drawing that becomes a project. -->
<input
	bind:this={fileInput}
	type="file"
	style="position: absolute; width: 0; height: 0; opacity: 0;"
	aria-label={t('projects.fromComputer.title')}
	accept=".openkerf,.zip,{DESIGN_FILES}"
	onchange={(e) => {
		const input = e.currentTarget as HTMLInputElement;
		const file = input.files?.[0];
		input.value = '';
		if (file) openProject(file);
	}}
/>

<!-- *Add a design…*: a file on this sheet, beside what is there. -->
<input
	bind:this={addInput}
	type="file"
	style="position: absolute; width: 0; height: 0; opacity: 0;"
	aria-label={t('topbar.add.aria')}
	accept={DESIGN_FILES}
	onchange={(e) => {
		const input = e.currentTarget as HTMLInputElement;
		const file = input.files?.[0];
		input.value = '';
		if (file) openFile(file);
	}}
/>

<div class="main">
	{#if burnScreen.open}
		<BurnScreen
			burn={burnScreen}
			{phase}
			live={progressIsLive(device, connection.online)}
			off={!connection.online ? t('transport.noServer') : control.needsToken ? t('reason.needsToken') : undefined}
			online={connection.online}
			head={device?.position.mm ?? null}
			heardAt={heardAt(device, connection.online, connection.since)}
			canStop={transportAllowed('stop', { able: control.capabilities?.actions, phase, blocked: control.needsToken || !connection.online })}
			canPause={transportAllowed('pause', { able: control.capabilities?.actions, phase, blocked: control.needsToken || !connection.online })}
			canResume={transportAllowed('resume', { able: control.capabilities?.actions, phase, blocked: control.needsToken || !connection.online })}
			onStop={() => {
				gridRun.stopped();
				control.stop();
			}}
			onPause={() => control.pause()}
			onResume={() => control.resume()}
			onClose={() => {
				burnScreen.close();
				tab = 'job';
				landFocus();
			}}
			onKept={outcomeKept}
			onTestGrid={() => {
				burnScreen.close();
				makeGrid();
			}}
		/>
	{/if}
	<!-- Out of reach while the burn screen lies over it, but not a window that was open
	     when the job began: that lies on top, and has to close. -->
	<div class="behind" inert={burnScreen.open && !dialogs.open}>
	<ToolRail
		writeOff={writeRefusal(actionContext)}
		compact={tablet}
		files={narrow}
		{projectInRail}
		bind:tool
		{canEdit}
		onOpenGrid={makeGrid}
		onOpenLibrary={() => (libraryOpen = true)}
		onOpenGenerators={() => (generatorsOpen = true)}
		onOpenClipart={() => (clipartOpen = true)}
		onOpenSeries={() => (seriesOpen = true)}
		controllerShown={controllerGate.ruida}
		controllerOff={controllerRefusal(controllerGate, canEdit, !connection.online)}
		onOpenController={() => (controllerOpen = true)}
		onPlaceImage={placeImage}
		{projectMenu}
	/>
	<!-- Sheets above the canvas: every sheet is a document of its own, so this is also
	     the place where you see which piece of material you are working on. -->
	<div class="stage">
		<!-- Everything between the top bar and the canvas measures itself.
		     The alarm card hangs below the top bar and, since the previous round, covered
		     the action bar and the sheet bar — precisely the two things you need while a
		     message is up. Measured with a USB failure: the card lay across the alignment
		     buttons and across the sheet bar's plus, and Playwright could not click
		     through it. The same approach as `--palette-height` below the canvas: measure,
		     do not calculate. -->
		<div class="bovenrand" bind:clientHeight={topEdgeHeight}>
		<!-- Align, group, mirror and the history: verbs on the selection, so against the
		     bed and not in the properties panel. See DESIGN-SYSTEM v4, "Where does an
		     action belong". -->
		<ActionBar
			history={historyActions(actionContext, handlers)}
			align={alignActions(actionContext, handlers)}
			arrange={arrangeActions(actionContext, handlers)}
			count={actionContext.count}
			compact={tablet}
			note={deeper ? t('canvas.deeper', { index: deeper.index, total: deeper.total }) : null}
			onMore={(event: MouseEvent) => {
				const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
				menuPoint = null;
				menu = {
					// `barMenu` picks the same menu a right-click would give in this state:
					// the selection's rows when there is one, the design's rows when there
					// is not. It used to be `objectMenu` always, and with nothing selected
					// that is nineteen grey rows under a button that says "All operations".
					label: t(hasSelection ? 'panel.selection' : 'menu.bed'),
					list: barMenu(actionContext, handlers),
					x: box.left,
					y: box.bottom + 4
				};
			}}
		/>
		<SheetTabs
			{sheets}
			{library}
			{canEdit}
			settingsOpen={inSight('sheet')}
			onSettings={() => (inSight('sheet') ? closePage() : openPage('sheet'))}
			onSwitched={async () => {
				design.select(null);
				await design.load();
			}}
		/>
		</div>
		<Canvas
			startOff={writeRefusal(actionContext)}
			onOpenProject={() => handlers.openProjects()}
			onAddDesign={() => handlers.addDesign()}
			material={sheetMaterial}
			progress={() => ({ burn: burnScreen, phase, live: progressIsLive(device, connection.online) })}
			onBringIn={canEdit ? () => arrange('rescue') : undefined}
			onMaterial={canEdit && sheets.active && sheets.active.material_id === null
				? () => openPage('material')
				: undefined}
			{quietPalette}
			picture={pages.preview}
			textMark={pages.open === 'text' ? textAt : null}
			onEditText={editText}
			onPointerMm={(point) => (pointerMm = point)}
			onContextObject={openObjectMenu}
			onDeeper={(info) => (deeper = info)}
			onContextCanvas={openCanvasMenu}
			bind:control={canvasControl}
			{device}
			{design}
			{edits}
			{canEdit}
			{tool}
			onEdited={() => design.load()}
			onDrawn={draw}
			onTextAt={(at) => {
				openPage('text');
				textAt = at;
			}}
			cameraSrc={camera.src}
			cameraOpacity={camera.opacity}
			{tiling}
			sheet={sheets.active
				? {
						name: sheets.active.name,
						width: sheets.active.width_mm,
						height: sheets.active.height_mm
					}
				: null}
			sheetId={sheets.active?.id ?? null}
			onContextNode={(e) => openNodeMenu(e)}
			onPath={async (points, closed) => {
				if (!canEdit) return;
				await edits.send('/api/design/path', { points, closed });
				await design.load();
			}}
			bind:cropping
			onCrop={async (rect) => {
				const id = design.selectedId;
				if (!id) return;
				await edits.send(`/api/design/elements/${encodeURIComponent(id)}/crop`, {
					x_mm: rect.x,
					y_mm: rect.y,
					width_mm: rect.width,
					height_mm: rect.height
				});
				await design.load();
				await loadImageState();
			}}
		/>
		{#if wow}
			<!-- Once, on starting: that is when it actually happens. -->
			<JobStart label={status.activeJob?.label ?? null} />
		{/if}
	</div>

	{#if tablet}
	<!-- On a tablet, 280 of 1024 pixels is a quarter of your work surface. The panel
	     may go while you are drawing; the machine buttons are in the top bar, so you
	     never lose the laser. -->
	<button
		class="panelgrip"
		aria-expanded={panelOpen}
		onclick={() => (panelOpen = !panelOpen)}
	>
		<!-- The grip is the pill; the button around it is 44px because a thumb needs that. -->
		<span class="pill" class:closed={!panelOpen} aria-hidden="true"><Icon name="chevron-right" /></span>
		<span class="vw">{panelOpen ? t('panel.collapse') : t('panel.expand')}</span>
	</button>
{/if}
<aside class="panel" bind:offsetWidth={panelRoom} bind:offsetHeight={panelHeight} class:job-panel={tab === 'job'} class:gone={tablet && !panelOpen} aria-label={t('panel.aria')}>
		<!-- The bell is in the same row but outside the tablist: according to ARIA a
		     tablist may only contain tabs, and axe otherwise counted the bell as a
		     missing child (aria-required-children). -->
		<div class="tabsrij">
		<!-- The chosen tab carries a solid 2px rule in the accent: it is the current
		     selection, which is what the accent is for. It was the marching kerf line,
		     and that motion means "the laser is burning" — under a tab it was
		     decoration, and it taught the eye to stop seeing it. -->
		<div class="tabs" role="tablist" aria-label={t('panel.aria')}>
			{#each TABS as item (item.id)}
				<button
					class="tab"
					role="tab"
					id="paneltab-{item.id}"
					aria-selected={tab === item.id}
					aria-controls={pages.open ? 'panel-page' : 'panel-tabpanel'}
					tabindex={tab === item.id ? 0 : -1}
					onclick={() => selectTab(item.id)}
					onkeydown={tabKeys}
				>
					{item.label}
				</button>
			{/each}
		</div>
			<!-- The fixed place for notifications. Beside the tabs and not floating above
			     the canvas: this panel is about *this* machine, and that is exactly what a
			     notification is about. The bell carries its own state — off or blocked is
			     something you have to be able to see without clicking. -->
			<button
				class="btn ghost icon bell"
				class:quiet={!notifications.active}
				aria-expanded={inSight('notifications')}
				title={notifications.active ? t('tabs.notifications.on') : t('tabs.notifications.off')}
				aria-label={notifications.active ? t('tabs.notifications.on') : t('tabs.notifications.off')}
				onclick={() => (inSight('notifications') ? closePage() : openPage('notifications'))}
			>
				<svg class="icon-svg" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
					<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
					<path d="M13.7 21a2 2 0 0 1-3.4 0" />
					{#if !notifications.active}
						<line x1="3" y1="3" x2="21" y2="21" />
					{/if}
				</svg>
			</button>
		</div>
		{#if pages.open}
			{@const off = writeRefusal(actionContext)}
			{@const tools = { pages, design, edits, off, onClose: closePage }}
			<div class="page-place" role="tabpanel" id="panel-page" aria-labelledby="paneltab-{tab}">
				{#if pages.open === 'corners'}
					<CornersPage {...tools} onApply={corners} />
				{:else if pages.open === 'offset'}
					<OffsetPage
						{...tools}
						onApply={(distance) =>
							applyPage(async () => {
								const { ok, ids } = await edits.offset(design.selectedIds, distance);
								// The new paths are in no layer yet: selected, one colour puts them in.
								return ok && { select: ids };
							})}
					/>
				{:else if pages.open === 'stencil'}
					<StencilPage
						{...tools}
						onApply={(bridge, per) =>
							applyPage(async () => (await edits.stencil(design.selectedIds, bridge, per)) && {})}
					/>
				{:else if pages.open === 'text'}
					<TextPage {...tools} at={textAt} onApply={placeText} />
				{:else if pages.open === 'material'}
					<PanelPage
						title={t('sheetMaterial.title')}
						onBack={() => (backToSheet ? openPage('sheet') : closePage())}
					>
						{#if sheets.active}
							<SheetMaterial
								{sheets}
								{library}
								sheet={sheets.active}
								layers={drawnLayers(design.operations).filter((layer) => !isGridLayer(layer))}
								{canEdit}
								onUse={useMaterial}
								onTestGrid={makeGrid}
							/>
						{/if}
					</PanelPage>
				{:else if pages.open === 'sheet'}
					{#if sheets.active}
						<SheetPage
							{sheets}
							{library}
							sheet={sheets.active}
							elements={design.elements?.length ?? 0}
							{canEdit}
							onBack={closePage}
							onMaterial={() => openPage('material')}
							onRemoved={async () => {
								closePage();
								design.select(null);
								await design.load();
							}}
						/>
					{/if}
				{:else}
					<PanelPage title={t('notifications.title')} onBack={closePage}>
						<NotificationCard {notifications} />
					</PanelPage>
				{/if}
			</div>
		{/if}
		<!-- Hidden and not gone: back from a page, the tab is as you left it. -->
		<div class="panel-scroll" class:flush={tab === 'layers'} hidden={pages.open !== null} role="tabpanel" id="panel-tabpanel" aria-labelledby="paneltab-{tab}">
			{#if tab === 'layers'}
				<LayersPanel
					{design}
					{edits}
					{canEdit}
					{library}
					sheet={sheets.active}
					onChooseMaterial={(id) => {
						// From the layer to the library, which is the direction the question
						// comes from: this shape has to be cut, so what is it made of? The
						// layer travels along, so the window opens with Apply already
						// pointed at it and one tap does the rest.
						libraryLayer = id;
						libraryOpen = true;
					}}
					onSheetMaterial={() => openPage('material')}
					onLayerChange={() => design.load()}
					onPrune={tidyUp}
				/>
			{:else if tab === 'design'}
				<DesignPanel
					bed={device?.bed?.width_mm && device?.bed?.height_mm
						? { width: device.bed.width_mm, height: device.bed.height_mm }
						: null}
					sheet={sheets.active
						? { width: sheets.active.width_mm, height: sheets.active.height_mm }
						: null}
					{design}
					{edits}
					{canEdit}
					{series}
					{applied}
					start={materialStart}
					onRotate={rotate}
					onUnlock={() => lockSelection(false)}
					box={design.liveBox}
					onSetPosition={setPosition}
					onSetSize={setSize}
					onArrange={arrange}
					image={imageState as never}
					onImageSet={(name, enabled, values) =>
						setImage({ adjustment: name, enabled, values })}
					onImageClear={() => setImage({ clear: true })}
					onBridges={setBridges}
					onBridgesOff={clearBridges}
					bridgeNote={again(bridgeNotice)}
					bridgeRevision={bridgeRevision}
					onImageDpi={async (dpi) => {
						const id = design.selectedId;
						if (!id) return;
						await edits.send(`/api/design/elements/${encodeURIComponent(id)}/image`, { dpi });
						await design.load();
					}}
				/>
			{:else}
				<JobPanel
					{device}
					{tiling}
					{series}
					events={status.events}
					{control}
					activeJob={status.activeJob}
					nothingBurns={design.burnsNothing}
					designLoaded={design.loaded}
					sheetName={sheetLabel(sheets.active?.name ?? '')}
					revision={design.revision}
					selectedIds={design.selectedIds}
					bind:preflight
					onJog={async (dx, dy) => {
						await edits.jog(dx, dy);
					}}
					onHome={async (force?: boolean) => {
						// `force` comes from the rotary question in the panel: the API refuses
						// homing while the rotary is on, and this is the confirmed way through.
						await edits.home(false, force);
					}}
					onUnlock={async () => {
						await edits.unlock();
					}}
					onLock={async () => {
						await edits.lock();
					}}
					profile={library.activeMachine}
					sheetId={sheets.active?.id ?? null}
					onSortLayers={async () => {
						if ((await edits.sortLayers()).ok) await design.load();
					}}
					onLayers={() => selectTab('layers')}
					onTestGrid={makeGrid}
					onMaterial={() => openPage('material')}
					onBurnScreen={status.snapshot?.burn ? () => (burnScreen.open = true) : undefined}
					onBringIn={() => arrange('rescue')}
					onShow={(ids) => design.selectMany(ids)}
					onCutPath={() => (cutPathOpen = true)}
					colorFor={(id) => design.colorFor(id)}
		onFocus={async (mm) => {
						await edits.send('/api/machine/focus', { distance_mm: mm });
					}}
				/>
			{/if}
		</div>
	</aside>
	</div>
</div>

<!-- Camera controls beside the canvas, not in the right-hand panel: you are looking at
     the bed while you switch it on. -->
{#if camera.state.available}
	<div class="camstrip">
		<button
			class="btn ghost mini cam"
			aria-pressed={camera.shown && camera.state.running}
			disabled={camera.busy || !canEdit}
			title={canEdit ? t('camera.title') : t('reason.needsToken')}
			onclick={() => (camera.state.running && camera.shown ? camera.stop() : camera.start())}
		>
			<svg class="icon-svg" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-2h6l2 2h4v11H3z"/><circle cx="12" cy="13" r="3.5"/></svg>
			{t('camera.button')}
		</button>
		{#if camera.shown && camera.state.running}
			<input
				type="range"
				min="0.1"
				max="1"
				step="0.05"
				aria-label={t('camera.opacity')}
				bind:value={camera.opacity}
			/>
			<button class="btn ghost mini cam" onclick={() => (calibrateOpen = true)}>
				{camera.state.calibrated ? t('camera.recalibrate') : t('camera.calibrate')}
			</button>
		{/if}
	</div>
	{#if camera.error}
		<!-- A long message does not belong in a pill-shaped bar: it becomes a blob then.
		     Its own frame, a readable line width, and dismissible. -->
		<div class="camerror notice danger" role="alert">
			<span class="notice-icon"><Icon name="danger" /></span>
			<p class="notice-body wrap">{again(camera.error)}</p>
			<button
				class="btn ghost icon"
				aria-label={t('common.dismiss')}
				title={t('common.dismiss')}
				onclick={() => (camera.error = null)}><Icon name="close" /></button
			>
		</div>
	{/if}
{/if}

<!-- Everything the app has to say, in one place at the top of the bed and over it: nothing
     on the page moves for a message. -->
<Message {control} {edits}>
	{#if projects.wentBack}
		<Notice tone="ok" live class="went-back">
			<span>{t('versions.restored', { when: i18n.dateTime(projects.wentBack) })}</span>
			<button class="link" onclick={() => (projects.wentBack = null)}>{t('common.close')}</button>
		</Notice>
	{/if}
	<!-- How the last job ended, on every tab: whoever looked away for a minute came back to
	     "Prepare" and nothing else. A test grid says it itself, with what to do next. -->
	{#if burnScreen.news && !(burnScreen.outcome === 'done' && gridRun.phase === 'burned' && !burnScreen.asks.length && !burnScreen.verdict)}
		<Notice tone={burnScreen.outcome === 'done' ? 'ok' : 'warn'} live class="job-ended">
			<span>{t(HOW_IT_ENDED[burnScreen.outcome!], {
				name: jobLabel(burnScreen.job),
				time: formatDuration(burnScreen.job?.elapsed_seconds ?? null)
			})}</span>
			<button class="link" onclick={() => (burnScreen.open = true)}>{t('burn.open')}</button>
			<button class="link" onclick={() => burnScreen.dismiss()}>{t('common.close')}</button>
			<HowItCameOut
				burn={burnScreen}
				off={writeRefusal(actionContext)}
				onKept={outcomeKept}
				onTestGrid={() => {
					burnScreen.dismiss();
					makeGrid();
				}}
			/>
		</Notice>
	{/if}
	{#if projects.current?.emptied && canEdit}
		<Notice tone="info" live class="emptied">
			<span>{t('projects.emptied')}</span>
			<button class="link" onclick={() => projects.putBack()}
				>{t('projects.emptied.back')}</button
			>
			<button class="link" onclick={() => projects.throwAway()}>{t('projects.emptied.drop')}</button>
		</Notice>
	{/if}
	{#if projects.failed}
		<Notice tone="danger" live class="not-saved">
			<span>{t('keeping.failed.notice', { reason: projects.trouble ?? '' })}</span>
			<button
				class="link"
				disabled={!canEdit}
				title={!canEdit ? t('reason.needsToken') : undefined}
				onclick={() => projects.busy || projects.save()}
			>{t('keeping.retry')}</button>
		</Notice>
	{/if}
	{#if tidied}
		<Notice tone={tidied.undo ? 'ok' : 'info'} live class="tidied">
			<span>{again(tidied.text)}</span>
			{#if tidied.undo}
				<button class="link" onclick={() => history('undo')}>{t('action.undo')}</button>
			{/if}
			<button
				class="link"
				onclick={() => {
					tidied = null;
					landFocus();
				}}>{t('common.close')}</button
			>
		</Notice>
	{/if}
	{#if layoutNotice}
		<Notice tone={warns ? 'warn' : 'ok'} live class="said">
			<span>{again(layoutNotice)}</span>
			<button class="link" onclick={() => (layoutNotice = null)}>{t('common.close')}</button>
		</Notice>
	{/if}
</Message>

<StatusBar
	pointerMm={pointerMm}
	elementCount={design.loaded ? design.elements.length : null}
	{device}
	machineState={machine}
	job={status.activeJob}
	connected={status.connected}
	{control}
	actions={!tablet}
/>

<!-- Libraries and tools as dialogs of their own: in 280px you cannot search and
     compare. See DESIGN-SYSTEM.md. -->
<!-- Both step aside for the question below: a window never lies on a window. -->
<Projects {projects} bind:open={() => projectsOpen && !projects.blocked, (open) => (projectsOpen = open)} onFromComputer={() => fileInput?.click()} />
<NameProject {projects} bind:open={nameOpen} copy={nameCopy} />
<Versions {projects} bind:open={() => versionsOpen && !projects.blocked, (open) => (versionsOpen = open)} />

<!-- Only when writing fails: going on would lose the latest change, so that is asked. -->
<Dialog
	title={t('keeping.ask.title')}
	bind:open={() => projects.blocked !== null, (open) => !open && (projects.blocked = null)}
	size="m"
>
	{#if stillNotSaved}<Notice tone="danger" live>{t('keeping.ask.failed')}</Notice>{/if}
	<p>
		{t('keeping.ask.body', {
			reason: projects.trouble ?? t('api.project.notWritten'),
			name: projects.shown
		})}
	</p>
	{#snippet footer()}
		<button class="btn" onclick={() => (projects.blocked = null)}>{t('common.cancel')}</button>
		<button
			class="btn danger"
			onclick={() => goOn('anyway')}
		>{t('keeping.ask.discard')}</button>
		<button
			class="btn primary"
			onclick={async () => {
				if (projects.busy) return;
				stillNotSaved = false;
				if (await projects.save()) await goOn('again');
				else stillNotSaved = true;
			}}
		>{t('keeping.retry')}</button>
	{/snippet}
</Dialog>

<!-- The prompt card floats and does not block: a job has just started, and that
     must not disappear behind a modal window. -->
{#if promptOpen && notifications.shouldAsk}
	<div class="vraagkaart" class:job-panel={tab === 'job'}>
		<NotificationCard {notifications} variant="prompt" onDone={() => (promptOpen = false)} />
	</div>
{/if}

{#if menu}
	<Menu menu={menu.list} label={menu.label} x={menu.x} y={menu.y} onClose={() => (menu = null)} />
{/if}

<!-- The cut path: a workspace, so a window of its own (the placement rule). The bed
     comes from the machine and the sheet from the project, so the path lies on the
     same two rectangles as the canvas draws. -->
<CutPath
	bind:open={cutPathOpen}
	revision={design.revision}
	bed={device?.bed ?? null}
	sheet={sheets.active}
	colorFor={(id) => design.colorFor(id)}
/>

<CameraCalibration bind:open={calibrateOpen} {camera} />

<Clipart bind:open={clipartOpen} {canEdit} onInserted={() => design.load()} />

<!-- One design burned once per row of a list. Every verb in here either reads or
     moves the pointer; the burning is the Job panel's button, at the machine. -->
<Series
	bind:open={seriesOpen}
	{series}
	{sheets}
	{library}
	{canEdit}
	onEditMaterial={() => {
		seriesOpen = false;
		openPage('material');
	}}
	onChanged={() => design.load()}
	onDeleteShape={async (id) => {
		// `.ok` and not the result itself: an EditResult is an object and therefore
		// always truthy, so `if (await …)` would reload the design after a refusal too.
		if ((await edits.remove([id])).ok) await design.load();
	}}
/>

<Generators
	bind:open={generatorsOpen}
	hasSelection={design.selectedIds.length > 0}
	selectedIds={design.selectedIds}
	busy={edits.busy}
	hasZAxis={design.layerCapabilities.z_step}
	listAttached={series.attached}
	onGenerate={async (what, body) => {
		const response = await post(`/api/design/generate/${what}`, {
			...body,
			ids: design.selectedIds
		});
		if (!response.ok) {
			const detail = await response.json().catch(() => null);
			return { error: apiError(response, detail?.detail) };
		}
		const result = await response.json().catch(() => null);
		await Promise.all([design.load(), sheets.load()]);
		// A sheet that appears silently is a surprise; say so.
		const used = result?.sheets ?? 1;
		return {
			notice:
				used > 1
					? t('notice.sheets.spread', { n: used })
					: null
		};
	}}
/>

{#if libraryOpen}
	<MaterialLibrary
		bind:open={libraryOpen}
		{library}
		operations={design.operations}
		sheetMaterialId={sheets.active?.material_id ?? null}
		sheetMaterialName={sheetMaterial}
		targetLayer={libraryLayer}
		currentLayer={currentLayer(drawnLayers(design.operations), design.palette)}
		sheetThicknessMm={sheets.active?.thickness_mm ?? null}
		{canEdit}
		onApplied={() => design.load()}
		token={token()}
		onMakeGrid={(id) => {
			// From the material to the grid: that is where the question arises.
			libraryOpen = false;
			gridMaterial = id;
			windowForms.gridFrom = {};
			makeGrid();
		}}
		onReadBoard={() => {
			// The same window, but the reader is coming back with a plank in their hand
			// rather than going out to burn one — so it opens at the half that reads a
			// board back.
			libraryOpen = false;
			readGrid();
		}}
	/>
{/if}

<!-- What the Ruida keeps in its own memory. Read when it opens and on "Read again",
     never on a timer: every read talks to the machine. -->
<ControllerFiles bind:open={controllerOpen} token={token()} />
<TabletAccess bind:open={tabletOpen} />

<TestGridWindow
	bind:open={gridOpen}
	bind:view={gridView}
	{library}
	{canEdit}
	materialId={gridMaterial ?? sheets.active?.material_id ?? null}
	thicknessMm={sheets.active?.thickness_mm ?? null}
	focusGrid={freshGrid}
	others={gridOpen ? inMm(design.elements) : []}
	room={sheets.active && {
		width: Math.min(sheets.active.width_mm, device?.bed?.width_mm || Infinity),
		height: Math.min(sheets.active.height_mm, device?.bed?.height_mm || Infinity)
	}}
	boxOf={gridBox}
	onGenerated={(id) => {
		// A freshly burned grid: step 3 should be on it straight away instead of
		// hanging on "choose a grid…".
		freshGrid = id;
		design.load();
		// A sheet without a material took the one of the grid.
		sheets.load();
	}}
	onCheck={checkGrid}
/>

<style>
	/* The two bars above the canvas as one block, so that it can measure itself. */
	.bovenrand {
		flex: none;
		display: flex;
		flex-direction: column;
	}
	.stage {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		/* The starting moment lays itself over the bed; that needs an anchor. */
		position: relative;
	}
	.camstrip {
		position: absolute;
		left: calc(var(--rail-width) + var(--space-4));
		/* --palette-height comes from the colour strip under the canvas (B2), which
		   measures itself. Without that term the camera pill lay across the first colour
		   swatches. Zero as long as there is no strip. */
		bottom: calc(var(--statusbar-height) + var(--space-3) + var(--palette-height, 0px) + var(--panel-under, 0px));
		z-index: 5;
		display: flex;
		align-items: center;
		gap: var(--space-2);
		padding: var(--space-1) var(--space-2);
		border-radius: var(--radius-dot);
		border: 1px solid var(--line);
		background: color-mix(in srgb, var(--surface-1) 92%, transparent);
		backdrop-filter: blur(6px);
		box-shadow: var(--shadow-float);
	}
	/* On a tablet there is no room at the bottom *beside* the zoom bar: at 768 the
	   camera pill lay half across it. It goes above it then. */
	@media (max-width: 1199px) {
		.camstrip {
			left: calc(var(--rail-width) + var(--space-3));
			bottom: calc(var(--statusbar-height) + var(--space-3) + 56px + var(--palette-height, 0px) + var(--panel-under, 0px));
		}
		.camerror {
			left: calc(var(--rail-width) + var(--space-3));
			bottom: calc(var(--statusbar-height) + var(--space-3) + 108px + var(--palette-height, 0px) + var(--panel-under, 0px));
		}
	}
	/* The shared ghost button, shaped to the pill it sits in. On is the current
	   choice, so its word may take the accent. */
	.cam {
		gap: var(--space-1);
		border-radius: var(--radius-dot);
	}
	.cam[aria-pressed='true'] { color: var(--accent); }
	.camstrip input[type='range'] { width: 90px; }
	/* The shared danger notice (tokens.css), placed and lifted off the stage. */
	.camerror {
		position: absolute;
		left: calc(var(--rail-width) + var(--space-4));
		bottom: calc(var(--statusbar-height) + var(--space-3) + 40px + var(--palette-height, 0px) + var(--panel-under, 0px));
		z-index: 5;
		max-width: 42ch;
		box-shadow: var(--shadow-float);
	}
	.camerror p { margin: 0; }
	/* The message contains a command on a line of its own; that must not be glued
	   together as one long slab of text. */
	.camerror .wrap { white-space: pre-wrap; flex: 1; }
	.camerror .btn.icon { margin: calc(-1 * var(--space-1)) calc(-1 * var(--space-1)) 0 0; }

	/* Bottom right, but *beside* the panel and not over it: that is exactly where the
	   spooler card with the progress of the job that has just started sits, and covering
	   that with the question "shall I tell you when it is done" is the wrong of the
	   wrong. The same widths as `.panel` below — two rules that belong together, so they
	   state beside each other. */
	.vraagkaart {
		position: fixed;
		right: calc(360px + var(--space-4));
		bottom: calc(var(--statusbar-height) + var(--space-4));
		z-index: 70;
		width: min(360px, calc(100vw - 380px - 2 * var(--space-4)));
	}
	@media (max-width: 1199px), (pointer: coarse) {
		.vraagkaart {
			/* Follows the panel width below; two rules that belong together. */
			right: calc(clamp(280px, 38vw, 324px) + var(--space-4));
			width: min(360px, calc(100vw - clamp(300px, 38vw + 20px, 344px) - 2 * var(--space-4)));
		}
	}
	@media (max-width: 1199px) and (orientation: portrait) {
		.vraagkaart {
			right: var(--space-4);
			bottom: calc(var(--statusbar-height) + var(--space-4) + var(--panel-under, 0px));
		}
	}

	.behind {
		display: contents;
	}
	/* On a low screen the tools ran on below the burn screen. */
	.behind[inert] {
		visibility: hidden;
	}
	.main {
		position: relative;
		flex: 1;
		display: flex;
		min-height: 0;
	}
	.panel {
		width: 360px;
		flex: none;
		background: var(--surface-1);
		border-left: 1px solid var(--line);
		display: flex;
		flex-direction: column;
		min-height: 0;
	}
	/* On a tablet the text is one step larger (15px instead of 13), but the
	   panel stayed 280px — which fits a fifth less on a line than on the desktop and
	   breaks layer names in the middle of a word. 280 × 15/13 ≈ 323: the same number of
	   characters per line as on the desktop.

	   A fixed 324px went wrong on the smallest tablet (gap B2): at 768 the canvas kept
	   316px and the panel was therefore *wider* than the work. Now the panel scales with
	   the window, with 324 as a ceiling so that the text line at 1024 and above stays
	   unchanged. Measured at 768: panel 292, canvas 348 — the canvas wins, as it
	   should. */
	@media (max-width: 1199px), (pointer: coarse) {
		.panel {
			width: clamp(280px, 38vw, 324px);
		}
	}

	.panel.gone { display: none; }
	/* The grip sits against the edge of the canvas, where your thumb already is. The
	   touch target is 44px wide, thumb size, but what you see is a pill in the middle. It
	   lies on the canvas: a column of its own was a blank strip beside the bed. */
	.panelgrip {
		position: relative;
		z-index: 5;
		align-self: center;
		flex: none;
		width: 44px;
		height: 72px;
		margin-left: -44px;
		display: grid;
		place-items: center;
		border: none;
		background: transparent;
		color: var(--text-2);
	}
	.panelgrip .pill {
		display: grid;
		place-items: center;
		width: 24px;
		height: 56px;
		border: 1px solid var(--line);
		border-radius: var(--radius-dot);
		background: var(--surface-1);
		box-shadow: var(--lift-1);
		transition: background var(--transition), color var(--transition);
	}
	/* Closed, the chevron points back towards the panel it opens. */
	.panelgrip .pill.closed :global(svg) { transform: rotate(180deg); }
	.panelgrip:hover .pill { background: var(--surface-2); color: var(--text-1); }
	.panelgrip:focus-visible { outline: none; }
	.panelgrip:focus-visible .pill { outline: 2px solid var(--accent); outline-offset: 2px; }
	.vw {
		position: absolute;
		width: 1px;
		height: 1px;
		overflow: hidden;
		clip-path: inset(50%);
	}
	.tabsrij {
		display: flex;
		flex: none;
		box-shadow: inset 0 -1px 0 var(--line);
	}
	.tabs {
		display: flex;
		flex: 1;
	}
	.tab {
		flex: 1;
		/* As high as the action bar beside it, so that their lines are one line. */
		min-height: max(var(--actionbar-height), var(--target-min));
		padding: var(--space-2) 0;
		font-weight: 500;
		line-height: var(--line-control);
		color: var(--text-2);
		position: relative;
		transition: color var(--transition);
	}
	.tab:hover {
		color: var(--text-1);
	}
	.tab[aria-selected='true'] {
		color: var(--text-1);
	}
	/* The current tab: a solid rule in the accent, on the row's own hairline. */
	.tab[aria-selected='true']::after {
		content: '';
		position: absolute;
		left: var(--space-4);
		right: var(--space-4);
		bottom: 0;
		height: 2px;
		border-radius: var(--radius-sharp);
		background: var(--accent);
	}
	/* The focus ring sits inside the row, so the panel edge does not clip it. */
	.tab:focus-visible {
		outline-offset: -2px;
	}
	.bell {
		align-self: center;
		margin-right: var(--space-1);
		color: var(--text-2);
	}
	/* Off is a state, not a fault: the struck-through bell already says so. No red,
	   because nothing is broken. */
	.bell.quiet {
		color: var(--text-2);
	}
	.panel-scroll {
		flex: 1;
		overflow-y: auto;
		padding: var(--space-4);
	}
	.page-place {
		flex: 1;
		min-height: 0;
		display: flex;
		flex-direction: column;
	}
	/* The Layers tab lays out its own height: its rows run from edge to edge and its edit
	   area stands at the bottom. It scrolls as a whole only in a window too low for both. */
	.panel-scroll.flush {
		padding: 0;
	}

	/* A tablet held upright: the panel lies under the bed, over the full width. Beside it the
	   bed kept half the screen at 820, with the panel closed to begin with. The same rule as
	   `screen.panelBelow`. */
	@media (max-width: 1199px) and (orientation: portrait) {
		.main {
			display: grid;
			grid-template: minmax(0, 1fr) auto / auto minmax(0, 1fr);
		}
		.main :global(.rail) { grid-row: 1 / 3; }
		.stage { grid-area: 1 / 2; }
		.panel {
			grid-area: 2 / 2;
			width: auto;
			height: 37vh;
			border-left: none;
			border-top: 1px solid var(--line);
		}
		/* Closed, the row of tabs stays: that is what opens it again. */
		.panel.gone { display: flex; height: auto; }
		.panel.gone > :global(:not(.tabsrij)) { display: none; }
		.tabsrij { padding-right: 44px; }
		.panelgrip {
			grid-area: 2 / 2;
			align-self: start;
			justify-self: end;
			height: 44px;
			margin: 0;
		}
		.panelgrip .pill { width: 32px; height: 32px; border: none; box-shadow: none; }
		.panelgrip .pill :global(svg) { transform: rotate(90deg); }
		.panelgrip .pill.closed :global(svg) { transform: rotate(-90deg); }
	}
</style>
