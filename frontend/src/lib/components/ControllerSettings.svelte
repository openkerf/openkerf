<script lang="ts">
	/**
	 * "What the controller says": the values a Ruida keeps in its own memory. Read-only.
	 *
	 * Shown on the machine-setup page for the active machine when it is a Ruida
	 * (`capabilities.controller.parameters`). It does not read when the page opens:
	 * reading talks to the machine and holds its line, so it waits for the button.
	 * No value here is an input; nothing on this section writes to the controller.
	 *
	 * Units follow one rule (`shownValue` in `$lib/controller`): a certain unit is
	 * converted for a reader, an uncertain one is shown as the controller's own number
	 * with "Unit not measured", and an address the sources only agree on by name carries
	 * "Address not verified". A value that did not come is a dash with its reason.
	 */
	import { onMount } from 'svelte';
	import Notice from './Notice.svelte';
	import Why from './Why.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import { list } from '$lib/i18n/core.ts';
	import type { Capabilities, Device } from '$lib/api';
	import {
		GROUPS,
		controllerRefusal,
		downloadBackup,
		missingReason,
		parameterLabel,
		readAt,
		readController,
		shownValue,
		warningText,
		type ControllerIdentity,
		type ControllerParameter,
		type IdentityAnswer,
		type ParametersAnswer,
		type ReadWarning
	} from '$lib/controller';

	let { machinePath }: { machinePath: string } = $props();

	let capabilities = $state<Capabilities | null>(null);
	let device = $state<Device | null>(null);

	/** The token the rest of the setup pages use; off loopback a read asks for it. */
	function token(): string {
		return typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '');
	}

	// What the page already knows, without asking the machine: the capabilities and
	// the device list come from the API's own snapshot, not from the controller.
	onMount(async () => {
		try {
			const [caps, devices] = await Promise.all([
				fetch('/api/capabilities').then((r) => (r.ok ? r.json() : null)),
				fetch('/api/devices').then((r) => (r.ok ? r.json() : []))
			]);
			capabilities = caps;
			device = (devices as Device[]).find((d) => d.active && d.path === machinePath) ?? null;
		} catch {
			capabilities = null;
		}
	});

	/** Only for the active machine, and only when it is a Ruida. */
	let shown = $derived(Boolean(capabilities?.controller?.parameters) && device !== null);
	let off = $derived(
		controllerRefusal(
			{
				ruida: Boolean(capabilities?.controller?.parameters),
				connected: device?.connection?.state === 'connected'
			},
			!(capabilities?.auth_required ?? false) || token() !== ''
		)
	);

	let identity = $state<ControllerIdentity | null>(null);
	let parameters = $state<ControllerParameter[] | null>(null);
	let stamp = $state<string | null>(null);
	let warning = $state<ReadWarning | null>(null);
	let refusal = $state<{ text: string; tone: 'warn' | 'danger' } | null>(null);
	let saved = $state<string | null>(null);
	let reading = $state(false);
	let backingUp = $state(false);

	/** Identity first, then the values — one after the other: two reads at once would
	 *  refuse each other (`controller.busyReading`). */
	async function read() {
		if (reading || backingUp) return;
		reading = true;
		refusal = null;
		saved = null;
		const who = await readController<IdentityAnswer>('identity', token());
		if (!who.ok) {
			refusal = { text: who.refusal, tone: who.tone };
			reading = false;
			return;
		}
		const values = await readController<ParametersAnswer>('parameters', token());
		reading = false;
		identity = who.answer.identity;
		if (!values.ok) {
			refusal = { text: values.refusal, tone: values.tone };
			warning = who.answer.warning;
			stamp = who.answer.read_at;
			return;
		}
		parameters = values.answer.parameters;
		stamp = values.answer.read_at;
		// The read with more unanswered questions says the most about a second program.
		const both = [who.answer.warning, values.answer.warning].filter((w): w is ReadWarning => w !== null);
		warning = both.sort((a, b) => b.unanswered - a.unanswered)[0] ?? null;
	}

	async function backup() {
		if (reading || backingUp) return;
		backingUp = true;
		refusal = null;
		saved = null;
		const result = await downloadBackup(token());
		backingUp = false;
		if (result.ok) saved = result.name;
		else refusal = { text: result.refusal, tone: result.tone };
	}

	let byGroup = $derived.by(() => {
		const groups = new Map<string, ControllerParameter[]>();
		for (const parameter of parameters ?? []) {
			if (parameter.group === 'identity') continue;
			groups.set(parameter.group, [...(groups.get(parameter.group) ?? []), parameter]);
		}
		return groups;
	});
	let warned = $derived(warningText(warning));
</script>

{#snippet missing(reason: string | null)}
	{@const why = missingReason(reason)}
	<span class="mono">—</span>
	<span class="help marker" title={why.long}>{why.short}</span>
{/snippet}

{#snippet rows(items: ControllerParameter[])}
	<table>
		<tbody>
			{#each items as parameter (parameter.key)}
				{@const value = shownValue(parameter)}
				<tr>
					<th scope="row">{parameterLabel(parameter)}</th>
					<td>
						{#if value.missing}
							{@render missing(value.missing)}
						{:else}
							<span class="mono">{value.unit ? `${value.text} ${value.unit}` : value.text}</span>
							{#if !value.measured}
								<span
									class="help marker"
									title={value.candidates.length
										? t('controller.unitCandidates', { units: list(value.candidates) })
										: undefined}>{t('controller.unitNotMeasured')}</span
								>
							{/if}
						{/if}
					</td>
					<!-- Its own column, so the label stays one line and the eye can run down
					     the values without stepping over a badge. -->
					<td class="trust">
						{#if parameter.confidence === 'names-agree'}
							<span class="badge" title={t('controller.notVerified.why')}>{t('controller.notVerified')}</span>
						{/if}
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
{/snippet}

{#if shown}
	<section class="controller" aria-labelledby="controller-title">
		<h2 class="label-section" id="controller-title">{t('controller.settings.title')}</h2>
		<p class="help">{t('controller.settings.help')}</p>

		<div class="actions">
			<button class="btn" onclick={read} disabled={Boolean(off) || reading || backingUp} title={off}>
				{reading
					? t('common.busy')
					: parameters
						? t('controller.readAgain')
						: t('controller.settings.read')}
			</button>
			<button
				class="btn"
				onclick={backup}
				disabled={Boolean(off) || reading || backingUp}
				title={off ?? t('controller.settings.backup.help')}
			>
				{backingUp ? t('common.busy') : t('controller.settings.backup')}
			</button>
		</div>
		{#if off}<p class="help">{off}</p>{/if}
		<Why>
			<p>{t('controller.settings.why')}</p>
			<p>{t('controller.settings.backup.help')}</p>
		</Why>

		{#if refusal}<Notice tone={refusal.tone} live>{refusal.text}</Notice>{/if}
		{#if warned}<Notice tone="warn" live>{warned}</Notice>{/if}
		{#if saved}<Notice tone="ok" live>{t('controller.settings.backup.done', { name: saved })}</Notice>{/if}

		{#if reading && !identity}
			<p class="help" role="status">{t('controller.reading')}</p>
		{/if}

		{#if identity}
			<p class="help" role="status">
				{reading ? t('controller.reading') : t('controller.readAt', { time: readAt(stamp) })}
			</p>

			<h3 class="label-section">{t('controller.identity.title')}</h3>
			<table>
				<tbody>
					<tr>
						<th scope="row">{t('controller.identity.model')}</th>
						<td>
							{#if identity.model}
								<span class="mono">{identity.model}</span>
							{:else if identity.card_id !== null}
								<span class="mono">—</span>
								<span class="help marker">{t('controller.identity.unknownModel')}</span>
							{:else}
								{@render missing(identity.missing.card_id)}
							{/if}
						</td>
					</tr>
					<tr>
						<th scope="row">{t('controller.param.cardId')}</th>
						<td>
							{#if identity.card_id_hex}
								<span class="mono">{identity.card_id_hex}</span>
							{:else}
								{@render missing(identity.missing.card_id)}
							{/if}
						</td>
					</tr>
					<tr>
						<th scope="row">{t('controller.param.firmware')}</th>
						<td>
							{#if identity.firmware}
								<span class="mono">{identity.firmware}</span>
							{:else}
								{@render missing(identity.missing.firmware)}
							{/if}
						</td>
					</tr>
				</tbody>
			</table>
		{/if}

		{#if parameters}
			<p class="help">{t('controller.settings.markers')}</p>
			{#each GROUPS as group (group.id)}
				{@const items = byGroup.get(group.id) ?? []}
				{#if items.length}
					{#if group.folded}
						<details class="fold">
							<summary>{t(group.label)}</summary>
							{@render rows(items)}
						</details>
					{:else}
						<h3 class="label-section">{t(group.label)}</h3>
						{@render rows(items)}
					{/if}
				{/if}
			{/each}
		{/if}
	</section>
{/if}

<style>
	.controller {
		display: grid;
		gap: var(--space-2);
		margin-top: var(--space-6);
		min-width: 0;
	}
	/* More room above a heading than below it, so each group reads as one block. */
	h3.label-section {
		margin-top: var(--space-4);
	}
	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
	}
	table {
		width: 100%;
		max-width: 760px;
		border-collapse: collapse;
	}
	th,
	td {
		padding: var(--space-1h) 0;
		border-bottom: 1px solid var(--line);
		text-align: left;
		vertical-align: baseline;
	}
	th {
		width: 40%;
		padding-right: var(--space-3);
		font-weight: 400;
		color: var(--text-1);
	}
	.trust {
		text-align: right;
		white-space: nowrap;
		width: 1%;
	}
	.marker {
		display: inline;
		margin-left: var(--space-2);
	}
	details.fold {
		margin-top: var(--space-2);
	}
	details.fold > table {
		margin-top: var(--space-1);
	}
	/* On a phone the badge goes under its value rather than pushing the row wide. */
	@media (max-width: 767px) {
		th {
			width: auto;
		}
		tr {
			display: grid;
			grid-template-columns: minmax(0, 1fr) auto;
		}
		.trust {
			grid-column: 1 / -1;
			text-align: left;
			width: auto;
			padding: 0 0 var(--space-1h);
		}
	}
</style>
