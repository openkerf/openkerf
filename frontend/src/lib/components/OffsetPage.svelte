<script lang="ts">
	/** A new path outside or inside the selection, with the result on the bed. */
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import type { DesignStore } from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import type { PanelPages } from '$lib/panel-page.svelte';
	import NumberField from './NumberField.svelte';
	import PanelPage from './PanelPage.svelte';
	import LeftOut from './LeftOut.svelte';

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
		onApply: (distanceMm: number) => Promise<void>;
	} = $props();

	const ids = $derived(design.selectedIds);
	const distance = $derived(typed(pages.offset.distance));
	const why = $derived(
		off ??
			(!ids.length
				? t('reason.pickShape')
				: pages.offset.distance === 'NaN'
					? t('field.first')
					: !distance
						? t('offset.fillIn')
						: null)
	);

	$effect(() => {
		void design.revision;
		const body = { ids: [...ids], distance_mm: distance };
		pages.follow(
			ids.join(),
			why === null ? (signal) => edits.look('/api/design/offset', body, signal) : null
		);
	});
</script>

<PanelPage
	title={t('offset.title')}
	onBack={onClose}
	refusal={pages.refusal}
	working={pages.working}
	status={distance && ids.length
		? t(distance > 0 ? 'offset.result.outside' : 'offset.result.inside', {
				n: ids.length,
				mm: i18n.number(Math.abs(distance))
			})
		: null}
	apply={{
		label: t('common.apply'),
		off: why,
		busy: edits.busy,
		run: () => distance && onApply(distance)
	}}
>
	<div class="fields">
		<NumberField
			label={t('offset.distance')}
			unit="mm"
			step={0.5}
			min={-500}
			max={500}
			bind:value={pages.offset.distance}
		/>
		<p class="help">{t('offset.explain')}</p>
		<p class="help">{t('offset.noLayer')}</p>
		<LeftOut {pages} {design} />
	</div>
</PanelPage>

<style>
	.fields {
		display: grid;
		gap: var(--space-3);
	}
</style>
