<script lang="ts">
	/**
	 * The Projects window: what is on the server, and — in `saveAs` mode — the name to
	 * save the work under.
	 *
	 * One window for both because they show the same list: choosing a row while saving
	 * fills the field, and an existing name asks before it is replaced. The name rule is
	 * applied while you type, as the machine-name field does it, so what is in the box
	 * is what the folder gets.
	 *
	 * Rename and Delete ask in the window itself, the same way the overwrite question
	 * does — never through `window.prompt`/`window.confirm`. `Offset.svelte` carries the
	 * reasoning: a browser dialog sits outside the theme, validates nothing, cannot be
	 * translated, and can be switched off by the user, at which point the button does
	 * nothing and says so to nobody.
	 */
	import Dialog from './Dialog.svelte';
	import Menu from './Menu.svelte';
	import Icon from './Icon.svelte';
	import Notice from './Notice.svelte';
	import EmptyState from './EmptyState.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import { cleanName, MAX_NAME, type ProjectEntry, type ProjectsStore } from '$lib/projects.svelte';
	import type { Menu as MenuList } from '$lib/actions';

	let {
		projects,
		open = $bindable(),
		mode = 'open',
		onOpen,
		onSaved,
		onDismissed
	}: {
		projects: ProjectsStore;
		open: boolean;
		mode?: 'open' | 'saveAs';
		/** The user chose a row to open; the page asks about unsaved work first. */
		onOpen?: (name: string) => void;
		onSaved?: (entry: ProjectEntry) => void;
		/**
		 * The window closed *without* a save landing — Escape, the cross, or the
		 * backdrop. Never fired after `onSaved`.
		 *
		 * A caller that set up a continuation to run once a save-as it opened lands
		 * (the unsaved-changes question does exactly this) must hear about the other
		 * way this window closes too, or that continuation outlives the window that
		 * was supposed to settle it and fires on a later, unrelated save instead —
		 * measured: New → the question → Save → Escape out of this window → a later
		 * Save as… under another name ran the stale "New" continuation and wiped it.
		 */
		onDismissed?: () => void;
	} = $props();

	let typed = $state('');
	/** The one question the window can be asking right now — never more than one. */
	type Ask =
		| { kind: 'overwrite'; name: string }
		| { kind: 'rename'; from: string; typed: string }
		| { kind: 'delete'; name: string };
	let ask = $state<Ask | null>(null);
	let rowMenu = $state<{ label: string; list: MenuList; x: number; y: number } | null>(null);
	/**
	 * The mode the window is in now. Opened to open a project on a server that has none,
	 * its empty state offers the one thing that makes the first — saving the work under a
	 * name — and that turns this same window into its save mode, rather than ending in a
	 * sentence with nothing to press.
	 */
	let switched = $state<'saveAs' | null>(null);
	const shown = $derived(switched ?? mode);
	// Plain, not `$state`: read only from inside the `open` effect below, at the
	// moment that effect itself decides whether this close was a save or not — never
	// a value anything else needs to react to.
	let opened = false;
	/** Closed by a definite action — a landed save, or a row's Open — rather than
	 *  a plain dismissal (Escape, the cross, the backdrop). */
	let settled = false;

	$effect(() => {
		if (open) {
			opened = true;
			settled = false;
			switched = null;
			projects.load();
			typed = projects.current?.name ?? '';
			ask = null;
		} else if (opened) {
			opened = false;
			if (!settled) onDismissed?.();
		}
	});

	/** A row's Open: settles the window the same as a landed save does, so the
	 *  parent (which closes it by setting `open = false` itself, once it has read
	 *  the name) is not mistaken for a dismissal.
	 *
	 *  The parent only closes the window once the open has actually landed — a
	 *  project can be gone by the time its row is clicked — so `settled` is undone
	 *  the moment a refusal comes back and the window is still open: from there a
	 *  real Escape/cross/backdrop is once again a dismissal, not a stray leftover
	 *  from this click. */
	function chooseOpen(name: string) {
		settled = true;
		onOpen?.(name);
	}
	$effect(() => {
		if (projects.error) settled = false;
	});

	const saveOff = $derived(
		projects.busy ? t('reason.busy') : cleanName(typed) === '' ? t('reason.needsProjectName') : undefined
	);
	const when = (iso: string) =>
		new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso));

	function nameTyped(event: Event & { currentTarget: HTMLInputElement }) {
		const field = event.currentTarget;
		const kept = cleanName(field.value);
		if (kept !== field.value.trim()) {
			const at = field.selectionStart ?? kept.length;
			field.value = kept;
			field.setSelectionRange(Math.min(at, kept.length), Math.min(at, kept.length));
		}
		typed = kept;
	}

	function renameTyped(event: Event & { currentTarget: HTMLInputElement }) {
		if (ask?.kind !== 'rename') return;
		const field = event.currentTarget;
		const kept = cleanName(field.value);
		if (kept !== field.value.trim()) {
			const at = field.selectionStart ?? kept.length;
			field.value = kept;
			field.setSelectionRange(Math.min(at, kept.length), Math.min(at, kept.length));
		}
		ask = { ...ask, typed: kept };
	}

	async function save(overwrite = false) {
		const name = cleanName(typed);
		if (!name) return;
		if (!overwrite && projects.taken(name)) {
			ask = { kind: 'overwrite', name };
			return;
		}
		const entry = await projects.save(name, overwrite);
		if (entry) {
			ask = null;
			// Before `open = false`, so the effect above sees it set the moment it
			// reacts to the close — this is what tells that effect not to call
			// `onDismissed`.
			settled = true;
			open = false;
			onSaved?.(entry);
		}
	}

	async function applyRename() {
		if (ask?.kind !== 'rename') return;
		const { from, typed: to } = ask;
		if (!to || to === from) {
			ask = null;
			return;
		}
		if (await projects.rename(from, to)) ask = null;
	}

	async function applyDelete() {
		if (ask?.kind !== 'delete') return;
		if (await projects.remove(ask.name)) ask = null;
	}

	function menuFor(entry: ProjectEntry, at: HTMLElement) {
		const box = at.getBoundingClientRect();
		rowMenu = {
			label: entry.name,
			x: box.right,
			y: box.bottom,
			list: [
				{
					items: [
						{
							id: 'project.rename',
							label: t('projects.rename'),
							run: () => (ask = { kind: 'rename', from: entry.name, typed: entry.name })
						},
						{
							id: 'project.delete',
							label: t('projects.delete'),
							danger: true,
							run: () => (ask = { kind: 'delete', name: entry.name })
						}
					]
				}
			]
		};
	}
</script>

<Dialog title={shown === 'saveAs' ? t('projects.saveAs.title') : t('projects.title')} bind:open size="m" footer={shown === 'saveAs' || ask ? projectFooter : undefined}>
	{#if projects.error}
		<Notice tone="danger" live>{projects.error}</Notice>
	{/if}
	{#if projects.list.length === 0}
		<EmptyState title={t('projects.empty.title')} text={t('projects.empty')}>
			{#snippet action()}
				{#if shown === 'open'}
					<button class="btn" onclick={() => (switched = 'saveAs')}>{t('projects.saveAs.title')}</button>
				{/if}
			{/snippet}
		</EmptyState>
	{:else}
		<div class="rows" role="list">
			<div class="head label-section"><span>{t('projects.column.name')}</span><span>{t('projects.column.saved')}</span><span></span></div>
			{#each projects.list as entry (entry.name)}
				<div
					class="row"
					class:current={entry.current}
					role="listitem"
					ondblclick={() => (shown === 'saveAs' ? (typed = entry.name) : chooseOpen(entry.name))}
				>
					<span class="name">{entry.name}{#if entry.current} <em>{t('projects.current')}</em>{/if}</span>
					<span class="when">{when(entry.saved_at)}</span>
					<span class="verbs">
						{#if shown === 'open'}
							<button class="btn open" onclick={() => chooseOpen(entry.name)}>{t('projects.open')}</button>
						{:else}
							<button class="btn" onclick={() => (typed = entry.name)}>{t('ux.projects.useName')}</button>
						{/if}
						<button class="btn ghost icon more" aria-haspopup="menu" aria-label={t('common.more')} title={t('common.more')} onclick={(e) => menuFor(entry, e.currentTarget as HTMLElement)}><Icon name="more" /></button>
					</span>
				</div>
			{/each}
		</div>
	{/if}
</Dialog>

	{#snippet projectFooter()}
	<div class="project-actions">
	{#if shown === 'saveAs'}
		<div class="saveas">
			<label class="field-label">
				<span>{t('projects.name')}</span>
				<input
					class="project-name"
					type="text"
					maxlength={MAX_NAME}
					value={typed}
					oninput={nameTyped}
					onkeydown={(e) => {
						if (e.key === 'Enter' && !saveOff) save(false);
					}}
				/>
			</label>
			<button class="btn primary save" disabled={Boolean(saveOff)} title={saveOff} onclick={() => save(false)}>{t('projects.save')}</button>
		</div>
	{/if}
	{#if ask?.kind === 'overwrite'}
		<p class="ask" role="alert">
			{t('projects.overwrite.ask', { name: ask.name })}
			<!-- The shared ask row: the way out first, the answer that overwrites last. -->
			<span class="ask-actions">
				<button class="btn" onclick={() => (ask = null)}>{t('common.cancel')}</button>
				<button class="btn danger" onclick={() => save(true)}>{t('projects.overwrite')}</button>
			</span>
		</p>
	{:else if ask?.kind === 'rename'}
		<div class="ask rename" role="alert">
			<label class="field-label">
				<span>{t('projects.rename.to', { name: ask.from })}</span>
				<input class="rename-name" type="text" maxlength={MAX_NAME} value={ask.typed} oninput={renameTyped} />
			</label>
			<span class="ask-actions">
				<button class="btn" onclick={() => (ask = null)}>{t('common.cancel')}</button>
				<button
					class="btn primary"
					disabled={!ask.typed || ask.typed === ask.from}
					title={!ask.typed ? t('reason.needsProjectName') : ask.typed === ask.from ? t('projects.rename.same') : undefined}
					onclick={applyRename}
				>{t('projects.rename')}</button>
			</span>
		</div>
	{:else if ask?.kind === 'delete'}
		<p class="ask" role="alert">
			{t('projects.delete.ask', { name: ask.name })}
			<span class="ask-actions">
				<button class="btn" onclick={() => (ask = null)}>{t('common.cancel')}</button>
				<button class="btn danger" onclick={applyDelete}>{t('projects.delete')}</button>
			</span>
		</p>
	{/if}
	</div>
	{/snippet}
{#if rowMenu}
	<Menu menu={rowMenu.list} label={rowMenu.label} x={rowMenu.x} y={rowMenu.y} onClose={() => (rowMenu = null)} />
{/if}

<style>
	.project-actions { width: 100%; }
	.rows { display: grid; gap: 2px; }
	.head, .row { display: grid; grid-template-columns: 1fr auto auto; gap: var(--space-3); align-items: center; padding: var(--space-2) var(--space-3); }
	.row { border-radius: var(--radius-field); min-height: 44px; }
	.row:hover { background: var(--hover); }
	.row.current .name { font-weight: 600; }
	.row em { font-style: normal; color: var(--text-2); font-size: var(--text-xs); margin-left: var(--space-2); }
	.when { color: var(--text-2); font-size: var(--text-sm); white-space: nowrap; }
	.verbs { display: flex; gap: var(--space-2); }
	.saveas { display: flex; gap: var(--space-2); align-items: end; margin-top: 0; }
	.saveas label { flex: 1; }
	/* The field as tall as the Save beside it. */
	.saveas input { min-height: max(36px, var(--target-min)); }
	.ask { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; margin-top: var(--space-3); }
	/* The question takes the room it needs and the answers hang at the end of the
	   line — the same row as in every other window (`.ask-actions` in tokens.css). */
	.ask .ask-actions { flex: 1; }
	.ask.rename label { flex: 1; min-width: 180px; }
	.ask.rename input { min-height: max(36px, var(--target-min)); width: 100%; }
</style>
