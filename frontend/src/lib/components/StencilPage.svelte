<script lang="ts">
	/**
	 * Make a stencil: bridge the parts a cut-out would set loose.
	 *
	 * The page says what it found before you decide anything. Two millimetres means nothing
	 * on its own; two millimetres across a gap of 2.4 mm is nearly the whole thickness of the
	 * letter.
	 */
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import type { DesignStore } from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import type { PanelPages, Preview } from '$lib/panel-page.svelte';
	import LeftOut from './LeftOut.svelte';
	import NumberField from './NumberField.svelte';
	import PanelPage from './PanelPage.svelte';
	import Why from './Why.svelte';

	type Report = Preview & {
		islands: number;
		bridges: number;
		shortest_mm: number | null;
		/** Islands with nowhere to put a bridge of this width. They fall out. */
		unbridged: number;
		/** Contours that do not close: they have no inside, so what falls out is not certain. */
		open_contours: number;
	};

	let {
		pages,
		design,
		edits,
		off,
		onClose,
		onApply
	}: {
		pages: PanelPages;
		design: DesignStore;
		edits: EditController;
		off?: string;
		onClose: () => void;
		onApply: (bridgeMm: number, perIsland: number) => Promise<void>;
	} = $props();

	const ids = $derived(design.selectedIds);
	const bridge = $derived(typed(pages.stencil.bridge));
	const per = $derived(Math.round(typed(pages.stencil.per) ?? 0));
	const usable = $derived(bridge !== null && bridge > 0 && per >= 1);
	const report = $derived(pages.preview as Report | null);

	const cannot = $derived(
		off ??
			(!ids.length
				? t('reason.pickShape')
				: Object.values(pages.stencil).includes('NaN')
					? t('field.first')
					: !usable
						? t('stencil.fillIn')
						: null)
	);
	// Not from the answer about the value before: that one may take seconds to be replaced.
	const why = $derived(
		cannot ?? (report && !report.bridges && !pages.working ? t('stencil.nothingToBridge') : null)
	);

	$effect(() => {
		void design.revision;
		const body = { ids: [...ids], bridge_mm: bridge, per_island: per };
		pages.follow(
			ids.join(),
			cannot === null ? (signal) => edits.look('/api/design/stencil', body, signal) : null
		);
	});

	// A bridge wider than the gap it spans is not wrong, but it is worth seeing.
	const tight = $derived(report?.shortest_mm != null && bridge !== null && bridge > report.shortest_mm);
</script>

<PanelPage
	title={t('stencil.title')}
	onBack={onClose}
	refusal={pages.refusal}
	working={pages.working}
	status={report?.bridges
		? `${t('stencil.found.islands', { n: report.islands })} ${t('stencil.found.bridges', { n: report.bridges })}`
		: cannot === null
			? t('stencil.looking')
			: null}
	apply={{
		label: t('common.apply'),
		off: why,
		busy: edits.busy,
		run: () => bridge !== null && onApply(bridge, per)
	}}
>
	<div class="page-fields">
		<div class="fields">
			<NumberField
				label={t('stencil.bridge')}
				unit="mm"
				step={0.5}
				min={0.6}
				max={100}
				bind:value={pages.stencil.bridge}
			/>
			<NumberField
				label={t('stencil.per')}
				step={1}
				whole
				min={1}
				max={6}
				bind:value={pages.stencil.per}
			/>
		</div>
		{#if report}
			{#if report.shortest_mm != null}
				<!-- `mm` and not `n`: `n` is the plural selector and does not go through `Intl`. -->
				<p class="help">{t('stencil.crossing', { mm: i18n.mm(report.shortest_mm) })}</p>
			{/if}
			{#if tight}<p class="help warn">{t('stencil.wide')}</p>{/if}
			{#if report.unbridged}
				<p class="help warn">{t('stencil.unbridged', { n: report.unbridged })}</p>
			{/if}
			{#if report.open_contours}
				<p class="help warn">{t('stencil.open', { n: report.open_contours })}</p>
			{/if}
			{#if report.bridges}<p class="help">{t('ux.stencil.testMaterial')}</p>{/if}
		{/if}
		<LeftOut {pages} {design} />
		<Why label={t('ux.stencil.help')}>{t('stencil.why')}</Why>
	</div>
</PanelPage>

<style>
	.page-fields {
		display: grid;
		gap: var(--space-3);
	}
	.fields {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-3);
		align-items: end;
	}
</style>
