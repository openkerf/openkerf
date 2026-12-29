<script lang="ts">
	/** Round or chamfer the corners of the selection, with the result on the bed. */
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import type { DesignStore } from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import type { PanelPages, Preview } from '$lib/panel-page.svelte';
	import NumberField from './NumberField.svelte';
	import Notice from './Notice.svelte';
	import PanelPage from './PanelPage.svelte';
	import Segmented from './Segmented.svelte';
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
		/** Why nothing can be changed now: no server, or no access code. */
		off?: string;
		onClose: () => void;
		onApply: (style: 'round' | 'chamfer', sizeMm: number) => Promise<void>;
	} = $props();

	const ids = $derived(design.selectedIds);
	const size = $derived(typed(pages.corners.size));
	const why = $derived(
		off ??
			(!ids.length
				? t('reason.pickShape')
				: pages.corners.size === 'NaN'
					? t('field.first')
					: size === null || size <= 0
						? t('corners.fillIn')
						: null)
	);

	$effect(() => {
		void design.revision;
		const body = { ids: [...ids], style: pages.corners.style, size_mm: size };
		pages.follow(
			ids.join(),
			why === null
				? (signal) => edits.look('/api/design/corners', body, signal)
				: null
		);
	});

	/** Which shapes get other corners, and how: in place, or as a path. */
	const made = $derived(
		pages.preview as (Preview & { rounded: string[]; paths: string[]; skipped: number }) | null
	);
</script>

<PanelPage
	title={t('corners.title')}
	onBack={onClose}
	refusal={pages.refusal}
	working={pages.working}
	status={size !== null && ids.length
		? t(pages.corners.style === 'round' ? 'corners.result.round' : 'corners.result.chamfer', {
				n: made ? made.rounded.length + made.paths.length : ids.length,
				mm: i18n.number(size)
			})
		: null}
	apply={{
		label: t('common.apply'),
		off: why,
		busy: edits.busy,
		run: () => size !== null && onApply(pages.corners.style, size)
	}}
>
	<div class="fields">
		<Segmented
			label={t('corners.styleAria')}
			options={[
				{ value: 'round' as const, label: t('corners.round') },
				{ value: 'chamfer' as const, label: t('corners.chamfer') }
			]}
			bind:value={pages.corners.style}
		/>
		<NumberField
			label={t('corners.size')}
			unit="mm"
			step={0.5}
			min={0.1}
			max={500}
			bind:value={pages.corners.size}
		/>
		{#if made?.paths.length}
			<Notice tone="warn">{t('corners.chamferWarning')}</Notice>
		{:else if made}
			<p class="help">{t('corners.roundKeeps')}</p>
		{/if}
		{#if made?.skipped}
			<Notice tone="warn" live>{t('notice.corners.skipped', { n: made.skipped })}</Notice>
		{/if}
		<LeftOut
			{pages}
			{design}
			together={{ code: 'corners.none', say: (shapes) => t('corners.left', { shapes }) }}
		/>
	</div>
</PanelPage>

<style>
	.fields {
		display: grid;
		gap: var(--space-3);
	}
</style>
