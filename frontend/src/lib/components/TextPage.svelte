<script lang="ts">
	/**
	 * A text: a new one at the place that was clicked, or the one that is selected.
	 *
	 * It grows on the bed while you type. What was typed for a new text stays until it is
	 * placed; changes to a text on the bed go when you cancel, and stay when you only look at
	 * something else.
	 */
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import { layerNamed, layerNumber, type DesignStore } from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import { NEW_TEXT, type PanelPages, type TextValues } from '$lib/panel-page.svelte';
	import FontPicker from './FontPicker.svelte';
	import NumberField from './NumberField.svelte';
	import PanelPage from './PanelPage.svelte';
	import Segmented from './Segmented.svelte';
	import { kindKey, layerLabel } from '$lib/layers';

	let {
		pages,
		design,
		edits,
		at = null,
		off,
		onClose,
		onApply
	}: {
		pages: PanelPages;
		design: DesignStore;
		edits: EditController;
		/** Where a new text goes; without it the page is about the selected text. */
		at?: { x: number; y: number } | null;
		off?: string;
		onClose: () => void;
		/** `id` is the text to change, `null` a new one. */
		onApply: (id: string | null, options: Record<string, unknown>) => Promise<void>;
	} = $props();

	const chosen = $derived(design.selectedElements.length === 1 ? design.selectedElements[0] : null);
	const text = $derived(at === null && chosen?.text ? chosen : null);
	const source = $derived(text ? JSON.stringify(text.text) : '');

	// Changes to this text that were left halfway, unless the text itself has changed since.
	$effect.pre(() => {
		if (!text?.text || pages.edited[text.id]?.source === source) return;
		pages.edited[text.id] = {
			source,
			values: {
				...NEW_TEXT,
				text: text.text.text,
				size: i18n.plain(text.text.font_size_mm ?? 10),
				spacing: i18n.plain(text.text.spacing ?? 1),
				align: text.text.align ?? 'start'
			}
		};
	});
	const values = $derived<TextValues | null>(
		at ? pages.newText : text ? (pages.edited[text.id]?.values ?? null) : null
	);

	const options = $derived(
		values && {
			text: values.text.trim(),
			font: values.font,
			font_size_mm: typed(values.size),
			spacing: typed(values.spacing),
			align: values.align,
			...(at ? { burn: values.burn } : {})
		}
	);
	const why = $derived(
		off ??
			(!options
				? t('reason.pickText')
				: !options.text
					? t('reason.needsText')
					: values?.size === 'NaN' || values?.spacing === 'NaN'
						? t('field.first')
						: !options.font_size_mm || options.font_size_mm <= 0
							? t('text.fillHeight')
							: !options.spacing || options.spacing <= 0
								? t('text.fillSpacing')
								: null)
	);

	$effect(() => {
		void design.revision;
		const body = { ...(at ? { x_mm: at.x, y_mm: at.y } : { id: text?.id }), ...options };
		pages.follow(
			at ? 'new' : (text?.id ?? ''),
			why === null ? (signal) => edits.look('/api/design/text/preview', body, signal) : null
		);
	});

	/** Where the new text goes, by the name the Layers tab has for it. */
	const goesTo = $derived.by(() => {
		const layer = at ? pages.preview?.layer : null;
		if (!layer) return null;
		const there = design.operations.find((op) => op.id === layer.id);
		const number = there ? layerNumber(design.design, there.id) : null;
		if (!there || number === null) return t('text.newLayer', { kind: t(kindKey(layer.type)) });
		return t(there.output ? 'text.goesTo' : 'text.goesToOff', { layer: layerNamed(number, layerLabel(there)) });
	});
	const shown = $derived(pages.preview?.shapes[0]);
	const short = $derived(
		options && options.text.length > 24 ? `${options.text.slice(0, 23)}…` : (options?.text ?? '')
	);

	function cancel() {
		if (text) delete pages.edited[text.id];
		onClose();
	}
</script>

<PanelPage
	title={at ? t('text.title') : t('ux.text.editTitle')}
	onBack={cancel}
	refusal={pages.refusal}
	working={pages.working}
	focusKey={at}
	status={shown
		? t('text.result', { text: short, x: i18n.number(shown.x_mm, 1), y: i18n.number(shown.y_mm, 1) })
		: null}
	apply={{
		label: at ? t('text.place') : t('common.apply'),
		off: why,
		busy: edits.busy,
		run: () => options && onApply(text?.id ?? null, options)
	}}
>
	{#if values}
		<div class="fields">
			<label class="field-label">
				<span>{t('text.label')}</span>
				<input type="text" bind:value={values.text} placeholder={t('text.placeholder')} />
			</label>
			{#if at}
				<div class="burn">
					<Segmented
						label={t('text.burn')}
						options={[
							{ value: 'engrave' as const, label: t('text.burn.engrave') },
							{ value: 'cut' as const, label: t('text.burn.cut') }
						]}
						bind:value={values.burn}
					/>
					<p class="help goes">
						{#if values.burn === 'cut'}{t('text.burn.cutWarn')}{/if}
						{goesTo ?? ''}
					</p>
				</div>
			{/if}
			<div class="row">
				<NumberField label={t('text.height')} bind:value={values.size} step={0.5} min={0.5} max={500} />
				<NumberField label={t('text.tracking')} bind:value={values.spacing} step={0.05} min={0.1} max={10} />
			</div>
			<label class="field-label">
				<span>{t('text.alignment')}</span>
				<select bind:value={values.align}>
					<option value="start">{t('text.left')}</option>
					<option value="middle">{t('text.centred')}</option>
					<option value="end">{t('text.right')}</option>
				</select>
			</label>
			<FontPicker
				folded
				bind:font={values.font}
				bind:fontName={values.fontName}
				sample={values.text}
				current={text?.text?.font ?? null}
			/>
		</div>
	{/if}
</PanelPage>

<style>
	.fields {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: var(--space-3);
	}
	.burn { display: grid; gap: var(--space-2); }
	/* Room for its line from the start, so nothing below it moves when the answer comes. */
	.goes { min-height: 1.4em; margin: 0; }
	.row {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-3);
		align-items: end;
	}
</style>
