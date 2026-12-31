<script lang="ts">
	/**
	 * Step 5.
	 *
	 * This page only said "the machine has been created" and put you in an empty work
	 * area. That is exactly where the whole task's first "now what?" fell: you have a
	 * machine, and nothing tells you how to get from nothing to a first cut. Now that
	 * route is there, in the order in which you walk it.
	 *
	 * It also claimed success without checking whether there was anything: anybody
	 * arriving here without `machine` in the URL read "The machine has been created".
	 */
	import { sheetLabel } from '$lib/sheet-name';
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import StarterOffer from '$components/StarterOffer.svelte';
	import Notice from '$components/Notice.svelte';
	import Why from '$components/Why.svelte';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import { createStore } from '$lib/setup.svelte';
	import { needsAddress } from '$lib/machines.svelte';
	import { SheetStore } from '$lib/sheets.svelte';

	const store = createStore();

	let machinePath = $derived($page.url.searchParams.get('machine') ?? '');
	let machine = $derived(store.machines.find((m) => m.path === machinePath) ?? null);
	let loaded = $state(false);
	let address = $state<unknown>('0.0.0.0');

	/**
	 * The sheet does not follow the machine by itself (gap E2).
	 *
	 * A sheet is a piece of material, not a copy of the bed — so scaling along *without*
	 * asking would silently stretch the 200 × 300 offcut you have just set up to bed size.
	 * But the opposite is what happens now: you set up a 610 × 406 bed and start your
	 * first design in a 310 × 210 frame that came from the *previous* machine and means
	 * nothing.
	 *
	 * Hence it is asked here, in the one place where the bed size has just changed: one
	 * line, two buttons, and the answer is final.
	 */
	const sheets = new SheetStore(() =>
		typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '')
	);
	let bed = $state<{ w: number; h: number } | null>(null);
	/** Answered (adjusted or left as it was): then the question is gone. */
	let sheetAnswer = $state<'adjusted' | 'kept' | null>(null);

	let sheetQuestion = $derived.by(() => {
		const sheet = sheets.active;
		if (!bed || !sheet || sheetAnswer) return null;
		// A tenth of a millimetre difference is rounding, not a mismatch.
		const differs =
			Math.abs(sheet.width_mm - bed.w) > 0.5 || Math.abs(sheet.height_mm - bed.h) > 0.5;
		return differs ? { sheet, bed } : null;
	});

	function size(value: number) {
		return i18n.number(value, 1);
	}

	async function useBedSize() {
		const ask = sheetQuestion;
		if (!ask) return;
		if (await sheets.update(ask.sheet.id, { width_mm: bed!.w, height_mm: bed!.h }))
			sheetAnswer = 'adjusted';
	}

	onMount(async () => {
		await store.loadMachines();
		if (machine) {
			const sheets = await store.loadSettings(machinePath);
			address = sheets.flatMap((s) => s.fields).find((f) => f.attr === 'address')?.value;
		}
		loaded = true;
		// The bed size in millimetres comes from the status: the engine's settings hand
		// back "24.0in", and that is the wrong unit to compute with here.
		await sheets.load();
		try {
			const response = await fetch('/api/status');
			if (!response.ok) return;
			const state = await response.json();
			const wanted = $page.url.searchParams.get('machine') ?? '';
			const dev =
				(state.devices ?? []).find((d: { path: string }) => d.path === wanted) ??
				(state.devices ?? []).find((d: { active: boolean }) => d.active);
			if (dev?.bed?.width_mm > 0 && dev?.bed?.height_mm > 0)
				bed = { w: dev.bed.width_mm, h: dev.bed.height_mm };
			// The sheet a new project starts with: as large as the bed of a machine we know,
			// and nobody said or drew anything on it. Then there is no choice to make. Any
			// other size is somebody's own, an offcut for one.
			const only = sheets.sheets.length === 1 && sheets.active;
			// 310 × 210 is the bed of the machine the engine starts with before there is one.
			const beds: { width_mm: number; height_mm: number }[] = [
				{ width_mm: 310, height_mm: 210 },
				...(state.devices ?? []).flatMap((d: { bed?: { width_mm: number; height_mm: number } }) => d.bed ?? [])
			];
			const aBed = beds.some(
				(one) =>
					only &&
					Math.abs(one.width_mm - only.width_mm) < 0.5 &&
					Math.abs(one.height_mm - only.height_mm) < 0.5
			);
			const asMade =
				only && aBed && only.name === 'Sheet 1' && only.material_id === null && only.thickness_mm === null;
			if (sheetQuestion && asMade) {
				const work = await fetch('/api/design');
				if (work.ok && (await work.json()).elements?.length === 0) await useBedSize();
			}
		} catch {
			/* without a bed size we do not ask the question — better nothing than a guess */
		}
	});

	const STEPS = [
		{ head: t('setup.done.draw.title'), hint: t('setup.done.draw.body') },
		{ head: t('setup.done.layer.title'), hint: t('setup.done.layer.body') },
		{ head: t('job.frame'), hint: t('setup.done.frame.body') },
		{ head: t('job.startJob'), hint: t('setup.done.start.body') }
	];
</script>

<svelte:head><title>{t('setup.head.done')}</title></svelte:head>

<section class="setup">
	{#if loaded && !machine}
		<!-- Without one in the address: the same words as the step before this. -->
		<h1 class="title">{machinePath ? t('setup.gone') : t('setup.noMachine')}</h1>
		<p>{machinePath ? t('setup.gone.path', { path: machinePath }) : t('setup.noMachine.body')}</p>
		<div class="ask-actions">
			<a class="btn primary" href="/setup">{t('setup.toOverview')}</a>
		</div>
	{:else}
		<h1 class="title">{machine ? t(needsAddress(machine, address) ? 'setup.added' : 'setup.ready', { machine: machine.label }) : t('setup.ready.plain')}</h1>
		{#if needsAddress(machine, address)}
			<div class="after">
				<Notice tone="warn">
					{t('setup.address.missing')}
					<a class="link" href="/setup/settings?machine={encodeURIComponent(machinePath)}#address"
						>{t('setup.address.enter')}</a
					>
				</Notice>
			</div>
		{/if}
		<p>{t('setup.firstJob')}</p>

		{#if sheetQuestion}
			<!-- A question, not a warning: nothing is broken, there is something to choose.
			     So a block of its own with two equal answers, and the step's one primary
			     stays "To the work area". -->
			<div class="card inset sheetask">
				<h2 class="title">{t('setup.sheetFits')}</h2>
				<p>
					{t('setup.sheetFits.body', {
						sheet: `${sheetLabel(sheetQuestion.sheet.name)}, ${size(sheetQuestion.sheet.width_mm)} × ${size(
							sheetQuestion.sheet.height_mm
						)} mm`,
						machine: machine?.label ?? t('setup.sheetFits.thisMachine'),
						bed: `${size(sheetQuestion.bed.w)} × ${size(sheetQuestion.bed.h)} mm`
					})}
				</p>
				<Why>{t('setup.sheetFits.offcut', { width: size(sheetQuestion.sheet.width_mm) })}</Why>
				<!-- Two outcomes that exclude each other: the one that leaves things as they
				     are first, the change last. -->
				<div class="ask-actions">
					<button class="btn" onclick={() => (sheetAnswer = 'kept')}>
						{t('setup.sheetLeave')}
					</button>
					<button class="btn" disabled={sheets.busy} title={sheets.busy ? t('reason.busy') : undefined} onclick={useBedSize}>
						{t('setup.sheetToBed')}
					</button>
				</div>
				{#if sheets.error}<Notice tone="danger" live>{again(sheets.error)}</Notice>{/if}
			</div>
		{:else if sheetAnswer === 'adjusted' && sheets.active}
			<div class="after">
				<Notice tone="ok" live>
					{t('setup.sheetNow', {
						sheet: sheetLabel(sheets.active.name),
						size: `${size(sheets.active.width_mm)} × ${size(sheets.active.height_mm)} mm`
					})}
				</Notice>
			</div>
		{/if}

		<h2 class="label-section firstcut">{t('setup.firstCut')}</h2>
		<ol class="gone">
			{#each STEPS as step, index (step.head)}
				<li>
					<span class="number">{index + 1}</span>
					<span class="text">
						<strong>{step.head}</strong>
						<span class="help">{step.hint}</span>
					</span>
				</li>
			{/each}
		</ol>

		<!-- The same card as at the top of the material library. Under the four steps: the
		     page says the machine is ready, so what it still asks may wait. Above them it
		     pushed the way to a first cut off a laptop screen. -->
		<div class="offer"><StarterOffer framed={false} /></div>

		<div class="ask-actions">
			<a class="btn" href="/setup">{t('setup.anotherMachine')}</a>
			<a class="btn primary" href="/">{t('setup.toWorkArea')}</a>
		</div>
	{/if}
</section>

<style>
	.offer:not(:empty) {
		margin-top: var(--space-6);
	}
	.firstcut {
		margin: var(--space-6) 0 var(--space-3);
	}
	.gone {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		gap: var(--space-3);
	}
	.gone li {
		display: flex;
		align-items: flex-start;
		gap: var(--space-3);
	}
	/* An order, not a selection: a quiet ring in ink, and the accent stays for the one
	   step pill above that says where you are. */
	.number {
		flex: none;
		width: 22px;
		height: 22px;
		display: grid;
		place-items: center;
		border: 1px solid var(--line);
		border-radius: var(--radius-dot);
		background: var(--surface-2);
		color: var(--text-1);
		font-size: var(--text-xs);
		font-variant-numeric: tabular-nums;
	}
	.text {
		display: grid;
		gap: var(--space-1);
		min-width: 0;
	}

	.sheetask {
		display: grid;
		gap: var(--space-2);
		margin-top: var(--space-6);
	}
	.sheetask p {
		margin: 0;
	}
	.sheetask .ask-actions {
		margin-top: var(--space-2);
	}
	.after {
		margin-top: var(--space-6);
	}
</style>
