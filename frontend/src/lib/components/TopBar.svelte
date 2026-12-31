<script lang="ts">
	import { machineStateLabel, STOP_KEY, type Device, type MachineState } from '$lib/api';
	import { tick } from 'svelte';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import LanguagePicker from './LanguagePicker.svelte';
	import { screen } from '$lib/screen.svelte';
	import { connection } from '$lib/connection.svelte';
	import Logo from './Logo.svelte';
	import Menu from './Menu.svelte';
	import Icon from './Icon.svelte';
	import NameField from './NameField.svelte';
	import { cleanName, type ProjectsStore } from '$lib/projects.svelte';
	import type { Menu as MenuList } from '$lib/actions';

	let {
		device,
		state: machineState,
		canStop,
		stopArmed = false,
		mayLeave = true,
		canEdit = false,
		narrow = false,
		canPause = false,
		canResume = false,
		paused = false,
		onPause,
		onResume,
		onStop,
		onFrame,
		frameOff,
		pauseOff,
		designLoaded = true,
		material = null,
		thicknessMm = null,
		onOpenMaterial,
		projects,
		mayName = false,
		projectMenu,
		onTablet
	}: {
		device: Device | null;
		state: MachineState;
		canStop: boolean;
		/** There is something to stop. The button always stays usable — if our state
		 *  detection is wrong you must not lose the emergency stop — but it only shouts
		 *  when it matters. */
		stopArmed?: boolean;
		/** May the app take you off the work area right now? `mayLeaveWorkArea` in
		 *  `api.ts` decides it, from the same phase `jobBusy` reads. */
		mayLeave?: boolean;
		canEdit?: boolean;
		/**
		 * @deprecated Ignored; the agreement lives in `$lib/screen.svelte`.
		 *
		 * Gap J9: this prop and the `@media (max-width: 1199px)` in JobControls were
		 * two sources for one rule. Both components now read
		 * `screen.controlsInBar`. The prop is still accepted so that the page does not
		 * have to change in the same step; it may go there.
		 */
		tablet?: boolean;
		/** Tablet width: the material chip says "Material" instead of "Choose
		 *  material" and keeps its name short. */
		narrow?: boolean;
		canPause?: boolean;
		canResume?: boolean;
		paused?: boolean;
		onPause?: () => void;
		onResume?: () => void;
		onStop: () => void;
		onFrame?: () => void;
		/** Why the outline cannot be shown now; absent when it can. */
		frameOff?: string;
		/** Why there is no pausing now; absent when there is. */
		pauseOff?: string;
		/** Has the design been read? Until it has, the frame button stays off but
		 *  gives no reason: "Nothing is on the bed" was said over a full one. */
		designLoaded?: boolean;
		/** The current sheet's material — what is being burned *into*. Belongs beside
		 *  the machine: together those two decide every setting downstream. Empty is a
		 *  valid state and says so. */
		material?: string | null;
		thicknessMm?: number | null;
		onOpenMaterial?: () => void;
		/** The open project: its name, and whether it is saved. */
		projects: ProjectsStore;
		/** May the name be changed here? Without a token it is only read. */
		mayName?: boolean;
		/** The project menu's rows, from `projectMenu` in `actions.ts`. */
		projectMenu: MenuList;
		/** Let a tablet in; absent anywhere but on the computer OpenKerf runs on. */
		onTablet?: () => void;
	} = $props();

	/**
	 * Het projectmenu.
	 *
	 * Fixed positioning, following the button's position: the bar scrolls internally
	 * (`overflow-x: auto`), so an absolutely placed menu is clipped at the bar's height
	 * and is then unusable.
	 */
	let projectOpen = $state(false);
	let projectPos = $state({ x: 0, y: 0 });

	function openProjectMenu(button: HTMLElement) {
		if (projectOpen) {
			projectOpen = false;
			return;
		}
		const box = button.getBoundingClientRect();
		// Aligned to the button's right edge, but never off screen.
		const width = 250;
		projectPos = {
			x: Math.max(8, Math.min(box.right - width, window.innerWidth - width - 8)),
			y: box.bottom + 6
		};
		projectOpen = true;
	}

	/** The name while it is being changed in the bar, or `null`. */
	let naming = $state<string | null>(null);
	let nameBox = $state<HTMLElement | null>(null);
	const KEEPING = {
		saving: 'keeping.saving',
		saved: 'keeping.saved',
		failed: 'keeping.failed'
	} as const;
	const MARK = { saving: 'more', saved: 'ok', failed: 'danger' } as const;
	/** The signs the field did not take. */
	let leftOut = $state('');
	const nameOff = $derived.by(() => {
		if (naming === null) return undefined;
		// An empty field is "never mind" and not a mistake.
		return cleanName(naming) === '' ? undefined : projects.refusal(naming);
	});

	function startNaming() {
		projects.load();
		projects.error = null;
		naming = projects.current?.name && !projects.current.untitled ? projects.current.name : '';
	}

	/** The field goes; from the keyboard the focus goes back to the name it stood in for. */
	async function stopNaming() {
		naming = null;
		await tick();
		nameBox?.querySelector<HTMLElement>('.project-name')?.focus();
	}

	/**
	 * What a screen reader hears of saving. Not every "Saving…" and "Saved": with two of
	 * those per change nobody can work. That it fails is said by the notice above the bed
	 * (an alert), so here only that it is right again.
	 */
	let heard = $state('');
	let wasFailed = false;
	$effect(() => {
		const state = projects.current?.keeping?.state;
		if (state === 'failed') {
			wasFailed = true;
			heard = '';
		} else if (state === 'saved' && wasFailed) {
			wasFailed = false;
			heard = t('keeping.saved');
		}
	});

	/** Enter keeps what is typed; walking away does too, but never argues about it. */
	async function giveName(leaving = false) {
		if (naming === null || projects.busy) return;
		const name = cleanName(naming);
		const same = name === projects.current?.name && !projects.current.untitled;
		const done =
			name === '' || same || (leaving && nameOff) ||
			(!nameOff && ((await projects.callIt(name)) || leaving));
		if (!done) return;
		if (leaving) naming = null;
		else await stopNaming();
	}

	// The top bar is always there; the listening to the screen width hangs here, so
	// the rest of the app does not have to do it again.
	$effect(() => screen.follow());

	/**
	 * Without a server this is no longer a control, and you have to see that.
	 *
	 * This was gap E1, and it was the most dangerous thing the round found. The Stop in
	 * this bar stayed clickable after the server had dropped out (measured at 1440 *and*
	 * 1024: `disabled` stayed `false`), while the Stop *in* the Job panel did go dead.
	 * On a tablet this bar is the only one carrying the controls — so there this was the
	 * *only* stop button, and it did nothing. You press, nothing visible happens, and
	 * you believe the machine is stopping.
	 *
	 * A button that does not arrive should not pretend. It goes dead, and the tooltip
	 * says what is going on *and* what to do instead: the button on the machine. That
	 * last part is half the answer; without that sentence you only have a dead
	 * button.
	 */
	let gone = $derived(!connection.online);
	let machineTitle = $derived(
		`${device?.label ?? t('topbar.machine.setup')} — ${machineStateLabel(machineState)}` +
			(device?.bed?.width_mm && device?.bed?.height_mm
				? ` · bed ${Math.round(device.bed.width_mm)} × ${Math.round(device.bed.height_mm)} mm`
				: '')
	);
	let stopTitle = $derived(
		gone
			? `${t('transport.noServer')} ${t('transport.noServer.stop')}`
			: stopArmed
				? t('transport.stop.now', { key: STOP_KEY })
				: // Only a controller that says it is idle, or only travelling, is proof that no
					// job runs. Otherwise the button says what we do know: OpenKerf runs none.
					device?.activity
					? t('transport.stop.armed', { key: STOP_KEY })
					: t('transport.stop.unknown', { key: STOP_KEY })
	);
	let pauseTitle = $derived(
		gone
			? `${t('transport.noServer')} ${t('transport.noServer.pause')}`
			: (pauseOff ?? t('transport.pause.title'))
	);
	let resumeTitle = $derived(
		gone
			? `${t('transport.noServer')} ${t('transport.noServer.resume')}`
			: t('transport.resume.title')
	);

	/**
	 * Shortcuts for pausing and stopping (gap J4).
	 *
	 * LightBurn has Pause and Ctrl+Break, and there they work even when the window is
	 * not in front. That last part we cannot do: a web page gets no key strokes when it
	 * does not have focus, and there is no browser that makes an exception for it. What
	 * we *can* do is this — anywhere in the app, on any tab, without having to find a
	 * panel first. Anybody who wants to stop the machine *without* looking at the screen
	 * uses the button on the machine; that is also where the tooltip points as soon as
	 * the server is gone.
	 *
	 * Pause is not on every keyboard (Apple has not shipped it for years), which is why
	 * there is a second route that exists everywhere.
	 */
	function sneltoets(e: KeyboardEvent) {
		// An open menu closes with Escape, even in the middle of typing a name.
		if (e.key === 'Escape' && projectOpen) {
			projectOpen = false;
			return;
		}
		const meta = e.ctrlKey || e.metaKey;
		// Stop: Ctrl/⌘ + full stop. One hand, no mode, and free in every browser. In a field
		// as well: every window opens with the focus in one, and with Ctrl or ⌘ held a full
		// stop types nothing.
		if (meta && (e.key === '.' || e.code === 'Period')) {
			e.preventDefault();
			if (canStop && !gone) onStop();
			return;
		}
		const target = e.target as HTMLElement | null;
		if (
			target?.isContentEditable ||
			['INPUT', 'TEXTAREA', 'SELECT'].includes(target?.tagName ?? '')
		) {
			return;
		}
		// Pause/resume: the Pause key, with or without Ctrl (Ctrl+Break sends the same
		// `key`). A toggle, because you press it twice.
		if (e.key === 'Pause') {
			e.preventDefault();
			if (gone) return;
			if (paused && canResume) onResume?.();
			else if (!paused && canPause && stopArmed) onPause?.();
		}
	}

	// While dragging, `box` reads the preview, so the fields follow along. They cannot
	// be edited then: you are already dragging.

	// "3 mm", not "3.0 mm", in the reader's notation: 3,5 in Dutch, 3.5 in English. With a
	// space that does not break, as everywhere else.
	let thickness = $derived(
		thicknessMm === null || thicknessMm === undefined
			? null
			: `${i18n.number(thicknessMm)}\u00a0mm`
	);
	let materialTitle = $derived(
		material
			? thickness
				? t('topbar.material.isThickness', { material, thickness: thickness })
				: t('topbar.material.noThickness', { material })
			: t('topbar.material.none')
	);
</script>

<svelte:window onkeydown={sneltoets} />

<!--
	The bar is state and machine verbs, in three weights.

	Quiet: the two state chips (what machine, what material) and the project menu —
	things you read, or open at the start and end of a session. Secondary: Show frame
	and Pause, bordered buttons you aim at deliberately. Strongest: Stop, red at every
	width and with its word at every width, full red while something is running.
	Import and Export are rows of the project menu, and preparing a job is the Job
	tab's: the bar no longer competes with the panel for the verb that starts a burn.
-->
<header class="topbar" class:narrow class:gone>
	<div class="brand" title={t('app.name')}><Logo /><span class="woord">OpenKerf</span></div>

	<!-- Machine first: the user always knows whether the laser "is there". Clicking
	     leads to the setup — which is also the route when there is no machine yet. -->
	<!-- Gap B3: on a tablet xTool shows the device as an object, with a picture of the
	     model. We do not, and deliberately — see the report for this round: we have no
	     artwork per board family and a wrong picture above a Ruida is a claim about
	     which machine you are touching. What the question underneath *does* deserve —
	     "which machine and how big" — is here in the tooltip and beside the bed on the
	     canvas, without making the bar wider (B6 measured that the room is gone). -->
	<!-- While something is burning this is not a link: the setup has no stop button and
	     no shortcut, so one click on your own machine name took both off the screen.
	     `mayLeaveWorkArea` decides that, beside `jobBusy`, so a second way out reads the
	     same rule. The chip keeps saying what it said; only the door is shut, with the
	     reason where the tooltip was. -->
	<svelte:element
		this={mayLeave ? 'a' : 'span'}
		class="machine identity"
		class:shut={!mayLeave}
		href={mayLeave ? '/setup' : undefined}
		title={mayLeave ? machineTitle : t('topbar.machine.busy')}
	>
		<span class="dot machinedot {machineState}" aria-hidden="true"></span>
		<span class="name">{device?.label ?? t('topbar.machine.setup')}</span>
		<span class="toestand">{machineStateLabel(machineState)}</span>
	</svelte:element>

	<!-- What with (machine) and what into (material) belong beside each other: together
	     they decide every setting that follows. Until now the material hung in a filter
	     in a dialog that you close again — see decision B1. -->
	<button
		class="machine material"
		class:empty={!material}
		disabled={!canEdit}
		title={materialTitle}
		onclick={onOpenMaterial}
	>
		<svg class="icon-svg" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8.5 12 4l9 4.5-9 4.5z"/><path d="M3 8.5V15l9 4.5 9-4.5V8.5"/></svg>
		<!-- On a narrow tablet "Choose material" is 49px that push the stop button off
		     the screen. One word beside a dashed border and a little plank invites just
		     as well, and the whole sentence is in the tooltip. -->
		<span class="what">
			<span class="name">{material ?? (narrow ? t('topbar.material.short') : t('topbar.material.choose'))}</span>
			{#if thickness}<span class="thickness">{thickness}</span>{/if}
		</span>
	</button>

	<div class="spacer"></div>

	<!-- The project: its name (press it to change it), whether it is saved, and the menu.
	     Below 880 px the menu is in the tool rail; the state stays, as a mark, and the
	     name as long as it fits. -->
	<div class="project" bind:this={nameBox}>
		{#if naming !== null}
			<NameField
				bind:value={naming}
				bind:leftOut
				label={t('topbar.project.name')}
				class="project-field"
				invalid={Boolean(nameOff)}
				onEnter={() => giveName()}
				onEscape={stopNaming}
				onLeave={() => giveName(true)}
			/>
		{:else}
			<button
				class="btn ghost project-name"
				disabled={!mayName}
				title={mayName ? t('topbar.project.rename', { name: projects.shown }) : t('reason.needsToken')}
				onclick={startNaming}
			>{projects.shown}</button>
		{/if}
		{#if projects.current?.name}
			<!-- All three words in one cell, so the bar does not move when it changes. -->
			{@const state = projects.current.keeping.state}
			{@const confirmed = projects.confirmed && state === 'saved'}
			{@const said = t('keeping.of', { name: projects.shown, state: t(KEEPING[state]) })}
			<span class="keeping {state}" class:confirmed>
				{#each Object.entries(KEEPING) as [one, words] (one)}
					<span class:on={state === one}>{t(words)}</span>
				{/each}
			</span>
			<span class="state-mark {state}" class:confirmed role="img" aria-label={said} title={said}>
				<Icon name={MARK[state]} />
			</span>
		{/if}
		<button
			class="btn ghost icon project-button"
			aria-haspopup="menu"
			aria-expanded={projectOpen}
			aria-label={t('topbar.project.aria', { name: projects.shown })}
			title={t('topbar.project.aria', { name: projects.shown })}
			onclick={(e) => openProjectMenu(e.currentTarget as HTMLElement)}
		><Icon name="chevron-down" /></button>
	</div>

	<span class="heard" role="status">{heard}</span>
	{#if naming !== null && (nameOff || projects.error || leftOut)}
		<p
			class="name-trouble"
			role="alert"
			style="left: {nameBox?.getBoundingClientRect().left ?? 0}px; top: {nameBox?.getBoundingClientRect().bottom ?? 0}px"
		>{nameOff ?? (again(projects.error) || leftOut)}</p>
	{/if}

	{#if projectOpen}
		<Menu menu={projectMenu} label={t('topbar.project.aria', { name: projects.shown })} x={projectPos.x} y={projectPos.y} onClose={() => (projectOpen = false)} />
	{/if}

	<span class="scheiding" aria-hidden="true"></span>

	<!-- The last check before you burn: does it fit, is it straight, is the clamp in
	     the way. The laser stays off. -->
	<button
		class="btn frame"
		disabled={frameOff !== undefined || !designLoaded || gone}
		title={gone
			? `${t('transport.noServer')} ${t('topbar.frame.noServer')}`
			: designLoaded
				? (frameOff ?? t('topbar.frame.title'))
				: undefined}
		onclick={onFrame}
	>
		<svg class="icon-svg" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="1" stroke-dasharray="4 3"/></svg>
		<!-- The word stays even on a tablet, because there this is a first-class
		     action and a thin dashed square says nothing. On a narrow bar only the
		     short form is left. Two whole labels rather than a word plus a
		     fragment: "show" on its own is not translatable, and in some languages
		     it does not even come second. -->
		<span class="btn-label stays lang">{t('topbar.frame')}</span>
		<span class="btn-label stays short">{t('topbar.frame.short')}</span>
	</button>
	<!-- Stopping is always possible, anywhere, in one tap. Full red only when something
	     is really running: a button raising an alarm for hours a day without a reason
	     teaches the user to ignore it, and then they miss it when it counts. -->
	<!-- Server dropped out: no red, no fill, and the word says where the stop is
	     *then*. A tooltip is no answer here — on a tablet, where this is the only stop
	     button, hover does not exist. -->
	<button
		class="btn danger stop"
		class:sluimer={!stopArmed && !gone}
		class:dood={gone}
		disabled={!canStop || gone}
		onclick={onStop}
		title={stopTitle}
	>
		<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="1.5"/></svg>
		<span class="btn-label stays"
			>{gone ? t('transport.stop.onMachine') : t('transport.stop')}</span
		>
	</button>
	<!--
		Pausing belongs beside stopping, at every width, and it keeps its place when
		nothing is running: a button that jumps as soon as the job starts is unfindable
		at exactly that moment. It comes after Stop, the way the running block in the
		right-hand panel reads (`JobControls`, `.now-actions`). Pause and Stop have
		opposing consequences — one saves your workpiece, the other throws it away — so
		24px stand between them.

		This sat behind `barCarries`, so on the desktop the top bar carried start and
		stop but *not* pause — that lived in the status bar, at the bottom of the screen.
		Two of the transport buttons together and the third somewhere else is the kind
		of inconsistency you only discover at the moment you need it.
	-->
	{#if paused}
		<button
			class="btn resume"
			disabled={!canResume || gone}
			title={resumeTitle}
			onclick={onResume}
		>
			<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>
			<span class="btn-label stays">{t('transport.resume')}</span>
		</button>
	{:else}
		<button
			class="btn pause"
			disabled={!canPause || !stopArmed || gone}
			title={pauseTitle}
			onclick={onPause}
		>
			<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="7" y="5.5" width="3.5" height="13" rx="1"/><rect x="13.5" y="5.5" width="3.5" height="13" rx="1"/></svg>
			<span class="btn-label stays">{t('transport.pause')}</span>
		</button>
	{/if}
	{#if onTablet}
		<button class="btn ghost icon tablet" title={t('tablet.title')} aria-label={t('tablet.title')} onclick={onTablet}>
			<Icon name="tablet" />
		</button>
	{/if}
	<LanguagePicker />
</header>

<style>
	.topbar {
		height: var(--topbar-height);
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-2);
		padding: 0 var(--space-3);
		background: var(--surface-1);
		/* Drawn inside: a border takes a pixel of the height, and then nothing in the bar can
		   stand in the middle of it. The bars below do the same. */
		box-shadow: inset 0 -1px 0 var(--line);
		/* Without these two the row of buttons pushes the *whole* page wider than the
		   screen — on a tablet you then scroll horizontally past your own app. */
		min-width: 0;
		overflow-x: auto;
		scrollbar-width: none;
	}
	.topbar::-webkit-scrollbar { display: none; }
	/* A button you can scroll away is not a button. So the bar must not hand out
	   anything that does not fit in it: everything gets `flex: none`, and what cannot
	   come along at 768 moves to the rail's menu (the project, below 880). */
	.topbar > :global(*) { flex: none; }

	/* Narrow screen: buttons show only their icon. The title is in the tooltip and the
	   aria-label, so no meaning is lost. The bound is at 1200px, not at 900: on a 1024
	   tablet the labels otherwise break over two lines and the bar grows with them. */
	/* A narrow window on the computer itself: the project's name needs this room more. */
	@media (max-width: 1023px) {
		.topbar .tablet { display: none; }
	}
	@media (max-width: 1199px) {
		/* `.topbar .frame .short`, three classes and not two: the `.btn-label.short
		   { display: none }` default further down this file has two, and at equal
		   specificity the later rule wins — so with two the frame lost its word on
		   every tablet (measured at 1024 and 800: both labels `none`, a 50 x 44 dashed
		   square) while the comment right below promised the opposite.
		   `tests/frame-word.test.ts` holds this. */
		.topbar .frame .short { display: inline; }
		/* The buttons that drive the machine keep their word: a little red square
		   without text is not an emergency stop. */
		.topbar :global(.btn-label:not(.stays)) { display: none; }
		/* The frame keeps its word — on a tablet this is a first-class action and a
		   thin dashed square says nothing — but only the short form: "Frame" next to
		   that square is unambiguous. */
		.topbar .frame .lang { display: none; }
		/* The whole brand goes, word *and* image.
		   The wordmark already cost 100px; the logo costs another 108 with its gap
		   (measured), and those are worth more here than a logo. On a tablet you know
		   which app you have open — you have just tapped it — and the tool rail on the
		   left already carries the identity. On a tablet this bar is the only one
		   carrying the emergency stop *and* the frame; that weighs more than a mark.
		   *This* is the room the frame comes back out of. */
		.topbar .brand { display: none; }
		/* The thickness stays — 3 mm birch cuts differently from 6 mm — and the name
		   gets the room that is left. The icon gives up that room: the name of your
		   material says more than a 16px plank. */
		.material svg { display: none; }
		/* Cut at ten characters it read "Thunder N…", and here no tooltip says the rest.
		   So the name takes two lines beside the state instead of more width; the bar has
		   the height for it. */
		.topbar .identity .name {
			display: -webkit-box;
			max-width: 17ch;
			font-size: var(--text-xs);
			line-height: 1.2;
			overflow-wrap: anywhere;
			white-space: normal;
			-webkit-box-orient: vertical;
			-webkit-line-clamp: 2;
			line-clamp: 2;
		}
		.topbar .identity .toestand { line-height: 1.2; }
	}
	/* Below 850px the frame loses its word after all.
	   Measured with the longest names this bar can get ("Thunder Nova 51 workshop" and
	   "Birch plywood transparent 18.5mm"): those 40px squeeze the material name down to
	   15px at 768 — one letter and an ellipsis. That is the wrong trade. What you burn
	   into decides, together with the machine, *every* setting that follows (decision
	   B1) and has no substitute; the frame has its dotted square, its fixed place beside
	   the controls and its tooltip. Without that word the name keeps 64px. */
	@media (max-width: 849px) {
		.topbar .frame .btn-label { display: none; }
		/* And without a server the material name drops away at 768 as well.
		   "Stop on the machine" is 60px wider than "Stop", and the material is the only
		   flexible thing in this bar, so it paid those 60px with its name: it read
		   "B  3mm" and that is not a chip but a remnant. Better gone explicitly. At the
		   moment the server is down the material is unchangeable and not what you are
		   looking at; the only question is where the stop is, and that answer may have
		   the whole width. Above 850px the chip stays — the room is there (measured). */
		.topbar.gone .material { display: none; }
	}
	/* That is where the menu of the project stops.
	   The material is the only flexible thing beside it: measured, the material name
	   shrank from 63px to 40px at 850 and to 7px at 768 once that button was there too —
	   "M…", and that is no longer a chip. What you burn into weighs more (decision B1) than
	   something you do at the start and end of a session, so below this width the orders
	   are in the tool rail's menu, *with* their words: see `projectInRail` in +page.svelte.

	   Whether the work is saved stays here, as a mark: this part takes the room nobody else
	   uses, never less than the mark, and shows the name when there is enough of it. */
	/* Just above that width the word beside the project pushed the material out: at 880 px
	   the bar was 44 px too wide and the material showed no letter of its name. */
	@media (min-width: 880px) and (max-width: 999px) {
		.topbar .keeping { display: none; }
		.topbar .state-mark { display: grid; }
	}
	/* And the frame its word, as below 850: those 66px are the difference between "P…" and
	   the name of what you burn into. */
	@media (min-width: 880px) and (max-width: 939px) {
		.topbar .frame .btn-label { display: none; }
	}
	@media (max-width: 879px) {
		.topbar .spacer,
		.topbar .scheiding,
		.topbar .project-button,
		.topbar .keeping { display: none; }
		.topbar .project {
			flex: 1 1 28px;
			justify-content: flex-end;
			min-width: 28px;
			container-type: inline-size;
		}
		.topbar .state-mark { display: grid; }
		.topbar .identity .name { max-width: 13ch; }
	}
	@container (max-width: 159px) {
		.topbar .project-name { display: none; }
	}
	/* Was 8ch across the whole tablet width, back when the brand still cost 120px. That
	   brand is gone, and that room goes to the two chips that together decide every
	   setting (decision B1): behind "Multiple…" you cannot see whether you are burning
	   plywood or plywood with a film on it. At 768 the `flex: 0 1 auto` below catches
	   the difference — the chip shrinks and the name truncates, and the bar does not
	   overflow. */
	.topbar.narrow .material .name { max-width: 12ch; }
	/* Safety net for whatever else ends up in this bar: the machine controls are fixed
	   (`flex: none` above), but as a last resort the material may shrink instead of
	   pushing the stop button off the screen. */
	.material { flex: 0 1 auto; min-width: 0; }
	.material .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
	/* A truncated material name is a shame but readable through the tooltip; a
	   truncated invitation ("Materia…") is incomprehensible. This selector has to beat
	   the rule above, so the whole chain is in it. */
	.topbar.narrow .material.empty .name { max-width: none; }
	.project { display: flex; align-items: center; min-width: 0; }
	.project-name {
		display: block;
		max-width: 20ch;
		padding-inline: var(--space-2);
		overflow: hidden;
		font-weight: 500;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.topbar.narrow .project-name { max-width: 12ch; }
	.project :global(.project-field) { width: 20ch; }
	.topbar.narrow .project :global(.project-field) { width: 16ch; }
	/* Room for the ring around the field, or it lies over the state beside it. */
	.project :global(.project-field) { margin-inline-end: var(--space-2); }
	/* The same three states as a mark, for a bar without room for the word. */
	.state-mark {
		display: none;
		flex: none;
		place-items: center;
		width: 28px;
		height: 28px;
		border-radius: var(--radius-field);
		color: var(--text-2);
	}
	.state-mark.failed { color: var(--danger); }
	.heard {
		position: absolute;
		width: 1px;
		height: 1px;
		overflow: hidden;
		clip-path: inset(50%);
	}
	.keeping {
		display: grid;
		padding: var(--space-1);
		border-radius: var(--radius-field);
		color: var(--text-2);
		font-size: var(--text-xs);
		white-space: nowrap;
	}
	.keeping > span { grid-area: 1 / 1; visibility: hidden; }
	.keeping > .on { visibility: visible; }
	.keeping.failed { color: var(--danger); font-weight: 600; }
	/* *Save* was pressed and it is saved: "Saved" was there already, so it lights up. */
	.keeping.confirmed,
	.state-mark.confirmed { background: var(--ok-tint); color: var(--ok); }
	/* Below the field and over the action bar: the bar scrolls, so it would cut it off. */
	.name-trouble {
		position: fixed;
		z-index: calc(var(--z-dialog) + 11);
		max-width: 320px;
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--line);
		border-radius: var(--radius-field);
		background: var(--surface-1);
		box-shadow: var(--shadow-float);
		color: var(--danger);
		font-size: var(--text-sm);
	}
	/* Narrow bar: the short label, wide bar: the long one. Two whole labels, so a
	   translation is never half a sentence. */
	.btn-label.short { display: none; }
	/* The document's things and the machine's verbs are two kinds of action; a hairline
	   says so without words. */
	.scheiding {
		width: 1px;
		align-self: stretch;
		margin: var(--space-3) var(--space-1);
		background: var(--line);
	}
	.brand {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		margin-right: var(--space-2);
		font-weight: 600;
		font-size: var(--text-md);
		letter-spacing: -0.01em;
	}
	/*
	 * The state chips are quiet: no fill and no border at rest, so they read as what
	 * they are — the state of the machine and of the sheet — and not as two more
	 * buttons beside the ones that move the head. They are still doors (the setup, the
	 * material), so they answer the pointer with the shared veil.
	 */
	.machine {
		white-space: nowrap;
		display: flex;
		align-items: center;
		gap: var(--space-2);
		min-height: max(40px, var(--target-min));
		padding: var(--space-1) var(--space-2);
		border-radius: var(--radius-field);
		/* Invisible, but present: the empty material button gets a dashed border, and
		   without this rule the bar jumps 2px as soon as you put a material in it. */
		border: 1px solid transparent;
		background: transparent;
		color: inherit;
		text-decoration: none;
		transition: background var(--transition);
	}
	/* --hover is a translucent veil and works on every surface. Gap D9. */
	.machine:hover:not(:disabled) {
		background: var(--hover);
	}
	/* Shut: the chip says exactly what it said, it is only no longer a door. Not grey —
	   the machine's state is the one thing that must stay readable while it burns. */
	.machine.shut { cursor: default; }
	.machine.shut:hover { background: transparent; }
	/* Nothing chosen yet is not an error, so no red and no exclamation mark. A dashed
	   border says "something still belongs here" and nothing else; as soon as there is a
	   material it becomes an ordinary chip. */
	.material.empty {
		border: 1px dashed color-mix(in srgb, var(--text-2) 45%, transparent);
		color: var(--text-2);
	}
	/* "Choose material" is shorter than a material name and may stay whole: truncated
	   to "Material…" it is no longer an invitation. */
	.material.empty .name { max-width: none; }
	.material.empty:hover:not(:disabled) { color: var(--text-1); }
	.material:disabled { cursor: not-allowed; }
	.material svg { color: var(--text-2); }
	/* Name and thickness on one line of writing: centred, the smaller one stood 2 px high. */
	.what { display: flex; align-items: baseline; gap: var(--space-2); min-width: 0; }
	.material .name {
		max-width: 24ch;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	/* The thickness is half the answer and must not drop away, but it does not have to
	   weigh as much as the name. */
	.thickness { flex: none; color: var(--text-2); font-size: var(--text-xs); }
	.toestand { display: block; font-size: var(--text-xs); color: var(--text-2); white-space: nowrap; }
	.identity { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: var(--space-2); row-gap: 0; }
	.identity .dot { grid-row: span 2; }
	/* 28ch on a wide bar: at 1440 the name stood cut at 18ch with 385 px free beside it. */
	.identity .name { max-width: 28ch; overflow: hidden; text-overflow: ellipsis; font-weight: 500; }
	@media (min-width: 1200px) and (max-width: 1499px) {
		.topbar .brand .woord { display: none; }
	}
	/* Size only. The colour of a state is one rule for the whole app, in
	   `tokens.css` under `.machinedot`. */
	.dot {
		width: 8px;
		height: 8px;
	}
	.spacer { flex: 1; }
	/*
	 * Stopping and pausing lie over an open window.
	 *
	 * A dialog covers the whole screen, its backdrop included, and that backdrop used
	 * to take the middle of these two buttons: measured with `elementFromPoint` at
	 * (1147, 24) with the cut-path window open, the answer was `DIV.backdrop` and not
	 * the button. `Ctrl/⌘ .` came through, but the argument for this button two
	 * hundred lines up is the tablet, and a tablet has no Ctrl.
	 *
	 * They stay *below* the alarm: something wrong with the machine outranks the
	 * button you were about to press. The three numbers are in `tokens.css`, and
	 * `tests/stop-reach.test.ts` measures this one in the running app.
	 */
	.btn.danger,
	.btn.pause,
	.btn.resume {
		position: relative;
		z-index: var(--z-transport);
	}
	/* The strongest verb in the bar: full red with white ink, and the heaviest word. */
	.btn.danger {
		background: var(--danger-solid);
		border-color: var(--danger-solid);
		color: var(--on-color);
		font-weight: 600;
		/* Stop and Pause have opposing consequences — one saves your workpiece, the
		   other throws it away. The bar gap is 8, so this margin makes it 24: the
		   minimum from DESIGN-SYSTEM v2 for targets with opposing consequences. */
		margin-right: var(--space-4);
	}
	.btn.danger:hover:not(:disabled) { background: var(--danger-solid); filter: brightness(1.06); }
	.btn.resume {
		background: var(--accent);
		border-color: var(--accent);
		color: var(--accent-ink);
	}
	/* Dormant: recognisable as the stop button (red border, red square), but not as an
	   alarm. With a running job the filled variant above wins. */
	.btn.danger.sluimer {
		background: var(--surface-1);
		border-color: var(--danger-solid);
		/* The word in ordinary text colour, the icon in red: the word stays as readable
		   as every other label in the bar (--danger on --surface-1 measures 5.32:1). The
		   red border plus the little red square carry the meaning instead. */
		color: var(--text-1);
	}
	.btn.danger.sluimer svg { color: var(--danger); }
	.btn.danger.sluimer:hover:not(:disabled) {
		background: var(--danger-solid);
		color: var(--on-color);
		filter: none;
	}
	.btn.danger.sluimer:hover:not(:disabled) svg { color: inherit; }
	/* The button that does not arrive.
	   Not "red but faded": a faded emergency stop still reads as an emergency stop, and
	   that is precisely the promise that cannot be kept here. So no more red, a dashed
	   border — the same sign the empty material button carries for "nothing here yet" —
	   and the word that says where the stop *is*. Drained like every disabled button,
	   never see-through: the text is now the message, and it has to be readable. */
	.btn.danger.dood,
	.btn.danger.dood:disabled {
		background: transparent;
		border: 1px dashed color-mix(in srgb, var(--text-2) 55%, transparent);
		color: var(--text-2);
	}
	.btn.danger.dood svg { color: var(--text-2); }
</style>
