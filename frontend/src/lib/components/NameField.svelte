<script lang="ts">
	/**
	 * The field for the name of a project: in the top bar, in the window that asks for a
	 * name, and for Rename in the window behind Open….
	 *
	 * A name is a file name, so what a file name cannot hold does not get into the field.
	 * The rule is `typedName`, one with `cleanName` and with the API's.
	 */
	import { t } from '$lib/i18n/index.svelte';
	import { refusedSigns, typedName } from '$lib/projects.svelte';

	let {
		value = $bindable(),
		leftOut = $bindable(''),
		label,
		class: name = '',
		invalid = false,
		onEnter,
		onEscape,
		onLeave
	}: {
		value: string;
		/** What was left out while typing, as a sentence: a sign may not vanish without a word. */
		leftOut?: string;
		/** What it is the field of, when no `<label>` stands around it. */
		label?: string;
		class?: string;
		invalid?: boolean;
		onEnter: () => void;
		/** Left out inside a window: there Escape closes the window. */
		onEscape?: () => void;
		onLeave?: () => void;
	} = $props();

	let field = $state<HTMLInputElement | null>(null);
	// It appears because somebody asked to type here, with the old name ready to go.
	$effect(() => {
		leftOut = '';
		field?.focus();
		field?.select();
	});

	function typed(input: HTMLInputElement) {
		const signs = refusedSigns(input.value);
		if (signs) leftOut = t('reason.nameChars', { chars: signs });
		const kept = typedName(input.value);
		if (kept !== input.value) {
			const at = Math.max(0, (input.selectionStart ?? kept.length) - (input.value.length - kept.length));
			input.value = kept;
			input.setSelectionRange(at, at);
		}
		value = kept;
	}
</script>

<input
	bind:this={field}
	class="name-field {name}"
	type="text"
	autocomplete="off"
	spellcheck="false"
	aria-label={label}
	aria-invalid={invalid || undefined}
	{value}
	oninput={(e) => {
		// Halfway through a Japanese word or an accent the text is the keyboard's.
		if (!(e as unknown as InputEvent).isComposing) typed(e.currentTarget);
	}}
	oncompositionend={(e) => typed(e.currentTarget)}
	onblur={onLeave}
	onkeydown={(e) => {
		if (e.isComposing) return;
		if (e.key === 'Enter') {
			e.preventDefault();
			onEnter();
		} else if (e.key === 'Escape' && onEscape) {
			e.preventDefault();
			e.stopPropagation();
			onEscape();
		}
	}}
/>

<style>
	.name-field {
		width: 100%;
		min-height: max(36px, var(--target-min));
	}
</style>
