<script lang="ts">
	/**
	 * The cut path before burning: order, travel and clock, in a window of its own.
	 *
	 * The placement rule says a workspace you look at and compare in gets its own
	 * window, and this is one: you come here to answer three questions — does it cut
	 * inside before outside, where does the head travel needlessly, and how long
	 * until it is done — and none of them fit beside a 220 px panel.
	 *
	 * This costs a whole cut plan (measured 2.5 s on 960 shapes, quadratic
	 * above it), so it is only built when somebody asks for it, and asking never
	 * holds up starting a job: the API answers "building" and this window polls.
	 *
	 * Drawing is per *layer*, not per step. One path element per layer for what is
	 * still to come and one for what is done: at the API's ceiling that is a handful
	 * of elements instead of 7,680, which is the difference between a scrubber that
	 * drags and one that does not.
	 */
	import { formatDuration } from '$lib/api';
	import {
		burnedAt,
		contourCount,
		contourStarts,
		contours as contourList,
		donePaths,
		headAt,
		indexAt,
		labelBox,
		stepPath,
		travelPath,
		travelShare,
		type CutPathAnswer,
		type PathStep
	} from '$lib/cutpath';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { layerLabel } from '$lib/layers';
	import Dialog from './Dialog.svelte';
	import Notice from './Notice.svelte';
	import EmptyState from './EmptyState.svelte';
	import Why from './Why.svelte';

	let {
		open = $bindable(),
		revision = 0,
		bed = null,
		sheet = null,
		colorFor
	}: {
		open: boolean;
		/** Goes up on every change in the design; the path follows it. */
		revision?: number;
		/** The machine's reach. Nullable per axis, because a device that has not said
		 *  yet reports nothing rather than zero. */
		bed?: { width_mm: number | null; height_mm: number | null } | null;
		sheet?: { name: string; width_mm: number; height_mm: number } | null;
		/** The same layer colour the canvas and the layer list show. */
		colorFor?: (operationId: string | null) => string;
	} = $props();

	/** How long a replay lasts, whatever the job lasts. A job of an hour played in
	 *  real time is not a preview; twenty seconds is long enough to follow the head
	 *  and short enough to watch twice. */
	const REPLAY_SECONDS = 20;
	/** The API answers within milliseconds; this is how often we ask again while it
	 *  is building. */
	const POLL_MS = 400;
	/**
	 * When a build is slow enough to say so.
	 *
	 * Was ten seconds, the pre-flight's patience, and at ten seconds the sentence was
	 * unreachable: the heaviest design the segment ceiling admits builds in 2.24 s
	 * (990 shapes, 7,920 segments, measured twice), 1.37 s for 500 shapes over four
	 * passes, and anything slower is refused before a build starts (0.08 s). So the
	 * patience is the build it was written for, not the estimate's.
	 */
	const PATIENCE_MS = 1_500;

	/**
	 * Three values, because there are three states and two of them used to share one.
	 *
	 * `undefined` is "not asked yet", `null` is "asked and the server did not answer".
	 * With both as null every open of the window flashed "the path cannot be fetched
	 * while the server is away" — measured in the DOM from t=5 ms to t=215 ms after
	 * Alt+P, on 127.0.0.1, for a design that was already cached. A false claim about
	 * the connection is worse than no claim.
	 */
	const ownId = $props.id();
	let answer = $state<CutPathAnswer | null | undefined>(undefined);
	let slow = $state(false);
	let now = $state(0);
	let playing = $state(false);

	let steps = $derived<PathStep[]>(answer?.state === 'ready' ? (answer.steps ?? []) : []);
	let total = $derived(answer?.state === 'ready' ? (answer.seconds ?? 0) : 0);
	let fragments = $derived(steps.map(stepPath));
	/** The lines to draw. A raster with its picture needs no frame: nothing burns there. */
	let lines = $derived(fragments.map((d, i) => (steps[i].k === 'raster' && steps[i].img ? '' : d)));
	let travel = $derived(travelPath(steps));
	let reached = $derived(indexAt(steps, now));
	let done = $derived(donePaths(steps, lines, reached));
	let head = $derived(headAt(steps, now));
	let share = $derived(travelShare(steps));
	let layers = $derived(answer?.state === 'ready' ? (answer.layers ?? []) : []);
	/** The areas a raster layer sweeps, each with what it leaves on the material. */
	let rasters = $derived(
		steps.flatMap((step, i) =>
			step.k === 'raster' && step.w !== undefined && step.h !== undefined
				? [{ i, op: step.op, img: step.img, x: step.x0 as number, y: step.y0 as number, w: step.w, h: step.h }]
				: []
		)
	);
	let areas = $derived(rasters.length ? burnedAt(steps, fragments, now).areas : null);
	/** The full path per layer, drawn once — this is what is still to come. */
	let whole = $derived.by(() => {
		const map = new Map<string, string[]>();
		steps.forEach((step, i) => {
			if (!lines[i]) return;
			const key = step.op ?? '';
			const list = map.get(key);
			if (list) list.push(lines[i]);
			else map.set(key, [lines[i]]);
		});
		return [...map].map(([id, list]) => ({ id, d: list.join('') }));
	});
	/** How much faster than the machine the replay runs. */
	let rate = $derived(total > 0 ? total / REPLAY_SECONDS : 1);
	/**
	 * The scrubber's grain, and why it is not the clock divided by a thousand.
	 *
	 * A range's reachable values are min + n·step, so a step of total/1000 left the end
	 * unreachable (297.42 of 297.72 measured) and one ArrowRight moved 0.3 s — about
	 * two hundred presses per displayed minute. Whole seconds instead, which the arrow
	 * keys and the clock beside them agree on, with the top rounded up so the end is
	 * one of the reachable values. Under twenty seconds a whole second is too coarse to
	 * see anything, and there it is a tenth, which the clock then shows too: with a job of
	 * nine seconds five presses in a row still read "0:00".
	 */
	let scrubStep = $derived(total >= 20 ? 1 : 0.1);
	let scrubMax = $derived(Math.ceil(total / scrubStep) * scrubStep);
	function clock(seconds: number) {
		if (total >= 20) return formatDuration(seconds);
		const tenths = Math.round(seconds * 10);
		// "0.5" without its nought, so the sign is the one of the reader's language.
		return formatDuration(Math.floor(tenths / 10)) + i18n.number((tenths % 10) / 10, 1).slice(1);
	}
	/**
	 * What the window is doing, for a reader who cannot see it.
	 *
	 * A live region has to be in the DOM *before* the change to announce it, so it
	 * stands outside the branches below. The refusals carry `role="alert"` of their
	 * own; this one is for the transitions nothing announced: building becoming ready,
	 * measured at 2.4 s on the heaviest design the ceiling admits.
	 */
	let status = $derived.by(() => {
		if (answer === undefined) return t('cutpath.building');
		if (answer === null) return t('cutpath.unreachable');
		if (answer.state === 'building') return t('cutpath.building');
		if (answer.state === 'ready')
			return t('cutpath.status.ready', {
				n: i18n.number(answer.steps_total ?? steps.length, 0),
				total: formatDuration(total)
			});
		return '';
	});

	/** What the canvas answers for a layer it does not know. Not a guess: it is the
	 *  literal fallback in `design.colorFor`, and it resolves to the same
	 *  rgb(91,100,112) as the travel stroke — measured on both. */
	const UNKNOWN_LAYER = 'var(--text-2)';

	function colour(id: string) {
		const given = colorFor?.(id || null);
		// A layer the design does not list — a hatch effect comes out of the plan with
		// its own id, and the engine gives it a fully transparent colour (#0000ff00,
		// measured). Drawing it in the travel grey put two different meanings in one
		// colour, with only a dash between them in the legend. Its own token instead.
		if (!given || given === UNKNOWN_LAYER) return 'var(--text-1)';
		return given;
	}

	/** The whole bed, or the work as large as it goes. Nobody pressed yet: the work, unless
	 *  that lies off the bed, because then the edge of the bed is what there is to see. */
	let pressed = $state<boolean | null>(null);
	let wholeBed = $derived(pressed ?? offBed(steps));
	/**
	 * The frame the drawing looks into, in millimetres.
	 *
	 * What burns. With the bed around it a piece of 110 × 50 mm was 128 px wide in a picture
	 * of 806, under its own number. The whole bed, plus anything that falls outside it, is
	 * one press away: that shows how the head gets there.
	 */
	/** The bed, but only when it has both its numbers; half a bed is not a rectangle. */
	let reach = $derived(
		bed && bed.width_mm && bed.height_mm
			? { width_mm: bed.width_mm, height_mm: bed.height_mm }
			: null
	);
	function offBed(all: PathStep[]) {
		if (!reach) return false;
		const { width_mm: w, height_mm: h } = reach;
		return all.some(
			({ k, w: wide = 0, h: high = 0, x0 = 0, y0 = 0, x1 = x0 + wide, y1 = y0 + high }) =>
				k !== 'move' && (Math.min(x0, x1, y0, y1) < -0.5 || Math.max(x0, x1) > w + 0.5 || Math.max(y0, y1) > h + 0.5)
		);
	}
	$effect(() => {
		if (!open) pressed = null;
	});
	let frame = $derived.by(() => {
		const work = steps.filter((step) => step.k === 'cut' || step.k === 'raster' || step.k === 'dot');
		const close = !wholeBed && work.length > 0;
		let x0 = close ? Infinity : 0;
		let y0 = close ? Infinity : 0;
		let x1 = close ? -Infinity : (reach?.width_mm ?? sheet?.width_mm ?? 0);
		let y1 = close ? -Infinity : (reach?.height_mm ?? sheet?.height_mm ?? 0);
		for (const step of close ? work : steps) {
			for (const [x, y] of [
				[step.x0, step.y0],
				[step.x1, step.y1],
				[step.x0! + (step.w ?? 0), step.y0! + (step.h ?? 0)],
				// The control points enclose the curve: an arch is higher than its two ends.
				...(step.c ?? []).flatMap((x, i, all) => (i % 2 ? [] : [[x, all[i + 1]]]))
			] as [number | undefined, number | undefined][]) {
				if (x === undefined || y === undefined || Number.isNaN(x + y)) continue;
				x0 = Math.min(x0, x);
				y0 = Math.min(y0, y);
				x1 = Math.max(x1, x);
				y1 = Math.max(y1, y);
			}
		}
		// A line or a point has no width of its own, and is no reason to show nothing.
		if (close && x1 >= x0 && y1 >= y0) {
			const least = Math.max(10, (x1 - x0) / 20, (y1 - y0) / 20);
			if (x1 - x0 < least) [x0, x1] = [(x0 + x1 - least) / 2, (x0 + x1 + least) / 2];
			if (y1 - y0 < least) [y0, y1] = [(y0 + y1 - least) / 2, (y0 + y1 + least) / 2];
		}
		if (x1 <= x0 || y1 <= y0) return null;
		const margin = Math.max(x1 - x0, y1 - y0) * (close ? 0.08 : 0.03);
		return { x: x0 - margin, y: y0 - margin, w: x1 - x0 + 2 * margin, h: y1 - y0 + 2 * margin };
	});
	/** Line widths and dot sizes are in millimetres like everything else here, so
	 *  they have to scale with the frame or a big bed gets hairlines. */
	let unit = $derived(frame ? Math.max(frame.w, frame.h) / 400 : 1);

	/**
	 * The numbers on the drawing, and the same order as text. The box each number
	 * claims is `labelBox` (in `$lib/cutpath`), which says why it is the size it is.
	 */
	let numbers = $derived(contourStarts(steps, { box: labelBox(unit) }));
	let order = $derived(contourList(steps));
	let contours = $derived(contourCount(steps));
	/** How many contours were folded into another number, for the note under the drawing. */
	let folded = $derived(numbers.reduce((sum, mark) => sum + mark.more, 0));
	/**
	 * The same order in sentences, one per contour.
	 *
	 * Each line is one whole sentence from the catalogue: the number, the layer, the
	 * size and where it starts. Built here and not in the markup so the two shapes of
	 * the sentence (with and without passes) stand beside each other.
	 */
	let orderLines = $derived.by(() => {
		const names = new Map(layers.map((layer) => [layer.id, layerLabel(layer)]));
		return order.map((contour) => {
			const values = {
				n: i18n.number(contour.n, 0),
				layer: names.get(contour.op ?? '') ?? t('cutpath.order.noLayer'),
				w: mm(contour.w),
				h: mm(contour.h),
				x: mm(contour.x),
				y: mm(contour.y),
				passes: i18n.number(contour.passes, 0)
			};
			return {
				n: contour.n,
				text: contour.passes > 1 ? t('cutpath.order.itemPasses', values) : t('cutpath.order.item', values)
			};
		});
	});

	// ------------------------------------------------------------------ loading

	/** Fetches, stores, and hands back what came in — the caller polls on it, and
	 *  reading `answer` back would only tell the type checker what it just assigned. */
	async function fetchOnce(): Promise<CutPathAnswer | null> {
		let latest: CutPathAnswer | null;
		try {
			const response = await fetch('/api/job/path');
			latest = response.ok ? await response.json() : null;
		} catch {
			// Unreachable is not an answer, and the window says so through `answer`
			// being null rather than pretending the design is empty.
			latest = null;
		}
		answer = latest;
		return latest;
	}

	/**
	 * Polling for as long as the window is open and the API is still building.
	 *
	 * Restarts on a design change, because a path of the drawing you have just
	 * edited is worse than no path: it looks right.
	 */
	$effect(() => {
		if (!open) return;
		void revision;
		let stopped = false;
		let timer: ReturnType<typeof setTimeout> | null = null;
		const patience = setTimeout(() => (slow = true), PATIENCE_MS);
		playing = false;
		now = 0;
		slow = false;
		// Not the previous answer: after an edit the old path is a picture of a design
		// that no longer exists, and it looks right.
		answer = undefined;
		(async function poll() {
			while (!stopped) {
				const latest = await fetchOnce();
				if (stopped || latest?.state !== 'building') break;
				await new Promise((resolve) => (timer = setTimeout(resolve, POLL_MS)));
			}
			clearTimeout(patience);
			if (stopped) return;
			slow = false;
			// It opens on the whole result; Play goes back to the beginning.
			now = total;
		})();
		return () => {
			stopped = true;
			if (timer) clearTimeout(timer);
			clearTimeout(patience);
		};
	});

	// ------------------------------------------------------------------ playing

	$effect(() => {
		if (!playing || !total) return;
		let handle = 0;
		let last = performance.now();
		const tick = (stamp: number) => {
			const step = ((stamp - last) / 1000) * rate;
			last = stamp;
			now = now + step;
			if (now >= total) {
				now = total;
				playing = false;
				return;
			}
			handle = requestAnimationFrame(tick);
		};
		handle = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(handle);
	});

	function toggle() {
		if (!total) return;
		// Pressing play at the end starts over; otherwise the button would do nothing
		// and look broken. "At the end" is within a scrubber step of the end, not
		// exactly on it: the range steps in whole seconds, so dragging the thumb fully
		// right used to land on 4:57 of 4:58 and the first press replayed 0.3 s and
		// stopped — measured at 300, 900 and 1800 ms after the press.
		if (!playing && now >= total - scrubStep) now = 0;
		playing = !playing;
	}

	/** "359.7 mm", and from a metre on "12.4 m". */
	function length(value: number) {
		return value < 1000 ? `${mm(value)} mm` : `${i18n.number(Math.round(value / 10) / 100)} m`;
	}

	function mm(value: number) {
		return i18n.number(Math.round(value * 10) / 10);
	}
</script>

<Dialog title={t('cutpath.title')} bind:open size="xl">
	<!-- Outside the branches on purpose: a live region only announces changes that
	     happen while it is already on the page. -->
	<p class="offscreen" aria-live="polite">{status}</p>
	{#if answer === undefined}
		<p class="help">{t('cutpath.building')}</p>
	{:else if answer === null}
		<Notice tone="danger" live>{t('cutpath.unreachable')}</Notice>
	{:else if answer.state === 'building'}
		<p class="help">{t('cutpath.building')}</p>
		{#if slow}
			<p class="help">{t('cutpath.building.slow')}</p>
		{/if}
	{:else if answer.state === 'empty'}
		<EmptyState title={t('cutpath.empty')} />
	{:else if answer.state === 'busy'}
		<Notice tone="info">{t('cutpath.busy')}</Notice>
	{:else if answer.state === 'too_big'}
		<Notice tone="warn" live>
			{t('cutpath.tooBig', {
				n: i18n.number(answer.planned_segments ?? 0, 0),
				limit: i18n.number(answer.limit ?? 0, 0)
			})}
		</Notice>
		<p class="help below">{t('cutpath.tooBig.hint')}</p>
	{:else if answer.state === 'failed'}
		<Notice tone="danger" live>{t('cutpath.failed', { message: answer.message ?? '' })}</Notice>
	{:else if answer.limited}
		<Notice tone="warn" live>
			{t('cutpath.limited', {
				n: i18n.number(answer.steps_total ?? 0, 0),
				limit: i18n.number(answer.step_limit ?? 0, 0)
			})}
		</Notice>
		<p class="help below">{t('cutpath.limited.totals', {
			time: formatDuration(answer.seconds),
			travel: length(answer.travel_mm ?? 0)
		})}</p>
	{:else if frame}
		<!-- The drawing with its player left, the numbers right: all of it in one look, at
		     both sizes. Stacked it was 168 px too long at 1440 and 264 at 1024, and then the
		     drawing scrolls away from the clock you are reading it by. -->
		<div class="cp">
		<div class="picture">
			<svg
				viewBox="{frame.x} {frame.y} {frame.w} {frame.h}"
				preserveAspectRatio="xMidYMid meet"
				role="img"
				aria-label={t('cutpath.aria', {
					n: i18n.number(answer.steps_total ?? steps.length, 0),
					total: formatDuration(total)
				})}
			>
				<!-- The bed and the sheet, so the path has something to lie on. Both get
				     a non-scaling stroke: a line in millimetres would be invisible on a
				     large bed. -->
				{#if reach}
					<rect class="bed" x="0" y="0" width={reach.width_mm} height={reach.height_mm} />
				{/if}
				{#if sheet}
					<rect class="sheet" x="0" y="0" width={sheet.width_mm} height={sheet.height_mm} />
				{/if}

				<!-- Travel first, underneath: it is the thing you look for, but it must
				     not cover the work. Dashed and thin, because it burns nothing. -->
				<path class="travel" d={travel} style:stroke-width={unit} style:stroke-dasharray="{unit * 3} {unit * 3}" />

				<!-- A raster shows what it burns, as the burn screen does: faint where the head
				     still has to come. Without a picture (past what the server sends) its area. -->
				{#each rasters as box (box.i)}
					{@const had = areas?.get(box.i)}
					{#if box.img}
						<image class="faint" href={box.img} x={box.x} y={box.y} width={box.w} height={box.h} preserveAspectRatio="none" />
					{:else}
						<rect class="faint" x={box.x} y={box.y} width={box.w} height={box.h} style:fill={colour(box.op ?? '')} />
					{/if}
					{#if had}
						<clipPath id="{ownId}-{box.i}"><rect x={had.x} y={had.y} width={had.w} height={had.h} /></clipPath>
						{#if box.img}
							<image href={box.img} x={box.x} y={box.y} width={box.w} height={box.h} preserveAspectRatio="none" clip-path="url(#{ownId}-{box.i})" />
						{:else}
							<rect x={had.x} y={had.y} width={had.w} height={had.h} opacity="0.55" style:fill={colour(box.op ?? '')} />
						{/if}
					{/if}
				{/each}

				<!-- What is still to come, faint, per layer. -->
				{#each whole as layer (layer.id)}
					<path class="ahead" d={layer.d} style:stroke={colour(layer.id)} style:stroke-width={unit * 1.2} />
				{/each}
				<!-- What is already burned, in full colour. -->
				{#each whole as layer (layer.id)}
					<path
						class="burned"
						d={done.get(layer.id) ?? ''}
						style:stroke={colour(layer.id)}
						style:stroke-width={unit * 2.4}
					/>
				{/each}

				<!-- The order. Numbers and not arrows: an arrow tells you a direction,
				     a number tells you *which* comes first, and that is the question
				     ("does it cut inside before outside"). -->
				{#each numbers as mark (mark.n)}
					<text
						class="order"
						class:passed={mark.t <= now}
						x={mark.x}
						y={mark.y}
						font-size={unit * 9}
						style:stroke-width={unit * 2.5}
						dx={unit * 3}
						dy={unit * -3}>{mark.more ? `${mark.n}+${mark.more}` : mark.n}</text
					>
				{/each}

				{#if head && now < total}
					<!-- The head. Hollow while it travels, solid while it burns: two codes
					     for one state, because on a busy path a colour alone is lost. -->
					<circle
						class="head"
						class:travelling={head.travelling}
						cx={head.x}
						cy={head.y}
						r={unit * 4}
						style:stroke-width={unit * 1.5}
					/>
				{/if}
			</svg>

			<!-- The transport. One row: play, the scrubber, the clock. -->
			<div class="transport">
				<button class="btn" onclick={toggle} aria-pressed={playing}>
					{playing ? t('cutpath.pause') : t('cutpath.play')}
				</button>
				<input
					type="range"
					min="0"
					max={scrubMax}
					step={scrubStep}
					value={now}
					aria-label={t('cutpath.scrub')}
					aria-valuetext={clock(now)}
					oninput={(event) => {
						playing = false;
						// Clamped, because the range's top is rounded up to a whole step so the
						// end is reachable at all: without the rounding the highest value was
						// 297.42 of 297.72 and Play did nothing on the first press.
						now = Math.min(total, Number((event.currentTarget as HTMLInputElement).value));
					}}
				/>
				<span class="clock mono">{clock(now)} / {clock(total)}</span>
				<button class="btn" aria-pressed={wholeBed} onclick={() => (pressed = !wholeBed)}>{t('cutpath.wholeBed')}</button>
			</div>
			<p class="help rate">
				{t('cutpath.rate', { n: i18n.number(Math.max(1, Math.round(rate)), 0) })}
			</p>

		</div>
		<div class="numbers">
			<!-- The numbers beside the picture. The travel share is the one that answers
			     "is my order any good": a third of the clock spent travelling is an
			     order problem, and no drawing says that as fast as one percentage. -->
			<dl class="sums">
				<div><dt>{t('cutpath.sum.time')}</dt><dd class="mono">{formatDuration(total)}</dd></div>
				<div>
					<dt>{t('cutpath.sum.burning')}</dt>
					<dd class="mono">{length(answer.cut_mm ?? 0)}</dd>
				</div>
				<div>
					<dt>{t('cutpath.sum.travelling')}</dt>
					<dd class="mono">
						{length(answer.travel_mm ?? 0)} · {i18n.number(Math.round(share * 100), 0)}%
					</dd>
				</div>
				<div>
					<dt>{t('cutpath.sum.contours')}</dt>
					<dd class="mono">{i18n.number(contours, 0)}</dd>
				</div>
			</dl>

			{#if !numbers.length && contours}
				<p class="help below">{t('cutpath.tooManyNumbers', { n: i18n.number(contours, 0) })}</p>
			{:else if folded}
				<p class="help below">{t('cutpath.cluster')}</p>
			{/if}

			<!-- The order in words. The drawing is one `role="img"` with one label, so
			     without this the answer to "what comes first" is graphics only — and on a
			     caption of eighteen letters the numbers are folded together anyway. -->
			{#if orderLines.length}
				<details class="fold order-list">
					<summary>{t('cutpath.order.title', { n: i18n.number(orderLines.length, 0) })}</summary>
					<ol>
						{#each orderLines as line (line.n)}
							<li>{line.text}</li>
						{/each}
					</ol>
				</details>
			{/if}

			<!-- The legend. Same colours as the canvas and the layer list, because a
			     third colour scheme for the same layers is a puzzle, not a legend. -->
			<ul class="legend">
				{#each layers as layer (layer.id)}
					<li>
						<span class="swatch" style:background={colour(layer.id)}></span>
						<span class="name">{layerLabel(layer)}</span>
						<span class="mono spec"
							>{layer.speed_mm_s === null ? '—' : i18n.number(layer.speed_mm_s)} mm/s · {layer.power_percent ===
							null
								? '—'
								: i18n.number(layer.power_percent)}%</span
						>
					</li>
				{/each}
				<li>
					<span class="swatch travelswatch"></span>
					<span class="name">{t('cutpath.legend.travel')}</span>
				</li>
			</ul>

			<!-- What this cannot promise. The time is the sum the start button and the
			     running job use as well; the acceleration in the corners is in none of
			     them. Saying so here is cheaper than a user standing beside a machine
			     that is two minutes late. -->
			<div class="below">
				<Why label={t('cutpath.honest.title')}>
					<p>{t('cutpath.honest.body')}</p>
				</Why>
			</div>
		</div>
		</div>
	{/if}
</Dialog>

<style>
	/* The window is at most `min(80vh, 760px)` high (Dialog); what is left for the picture
	   is that without its title, its padding, the player and the line under it. */
	.cp {
		--room: calc(min(80vh, 760px) - 7rem);
		display: grid;
		grid-template-columns: minmax(0, 1fr) 16.5rem;
		gap: var(--space-4);
		align-items: start;
	}
	/* A long list of layers scrolls beside the drawing, not the drawing with it. */
	.numbers {
		max-height: var(--room);
		overflow-y: auto;
	}
	svg {
		display: block;
		width: 100%;
		height: calc(var(--room) - 6rem);
		background: var(--surface-2);
		border-radius: var(--radius-field);
	}
	/* The bed is the machine's reach; the sheet is your material on it. */
	.bed {
		fill: var(--bed);
		stroke: var(--text-2);
		stroke-width: 1.5;
		vector-effect: non-scaling-stroke;
	}
	.sheet {
		fill: none;
		stroke: var(--text-2);
		stroke-width: 1;
		stroke-dasharray: 8 5;
		vector-effect: non-scaling-stroke;
	}
	.travel {
		fill: none;
		stroke: var(--text-2);
		opacity: 0.75;
	}
	.faint {
		opacity: 0.18;
	}
	.ahead {
		fill: none;
		opacity: 0.3;
		stroke-linejoin: round;
	}
	.burned {
		fill: none;
		stroke-linejoin: round;
		stroke-linecap: round;
	}
	/* A halo in the drawing's own ground under each number, so a label stays legible
	   where it crosses a path. */
	.order {
		fill: var(--text-2);
		font-family: var(--font-mono);
		paint-order: stroke;
		stroke: var(--surface-2);
		stroke-linejoin: round;
	}
	.order.passed {
		fill: var(--text-1);
		font-weight: 600;
	}
	.head {
		fill: var(--accent);
		stroke: var(--surface-1);
	}
	/* Hollow while travelling: the head is on its way to work, not at work. */
	.head.travelling {
		fill: none;
		stroke: var(--accent);
	}
	.transport {
		display: flex;
		align-items: center;
		gap: var(--space-3);
		margin-top: var(--space-3);
	}
	.transport input[type='range'] {
		flex: 1;
		min-width: 120px;
	}
	.clock {
		font-variant-numeric: tabular-nums;
		color: var(--text-1);
	}
	.rate {
		margin-top: var(--space-1);
	}
	.below {
		margin-top: var(--space-2);
	}
	.sums {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-3) var(--space-6);
		margin: 0;
	}
	/* Each sum is a little column of its own. Without this the browser lays the
	   `dt`s out as one line and the `dd`s underneath, and the screen read "On the
	   clockBurning" — measured on the first shot. */
	.sums > div {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
		/* And wide enough for its own label: without `max-content` the column takes
		   the width of the number under it and the label runs into the next one — the
		   screen read "On the clockBurning". */
		min-width: max-content;
	}
	.sums dt {
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.sums dd {
		margin: 0;
		font-variant-numeric: tabular-nums;
	}
	.legend {
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
		margin: var(--space-4) 0 0;
		padding: 0;
		list-style: none;
		font-size: var(--text-xs);
	}
	.legend li {
		display: flex;
		align-items: center;
		gap: var(--space-1h);
	}
	.legend .name { min-width: 0; overflow-wrap: break-word; }
	.legend .spec { margin-inline-start: auto; white-space: nowrap; }
	.swatch {
		flex: none;
		width: 14px;
		height: 4px;
		border-radius: var(--radius-sharp);
	}
	/* The travel swatch has to read as the dashed line it stands for, or the legend
	   claims a colour that is not on the drawing. */
	.travelswatch {
		height: 0;
		border-top: 2px dashed var(--text-2);
		border-radius: 0;
	}
	.legend .spec {
		color: var(--text-2);
	}
	.mono {
		font-family: var(--font-mono);
	}
	/* A live region has to be in the DOM to announce anything, and it has nothing to
	   show: off the screen, not `display: none` (which is not announced either). */
	.offscreen {
		position: absolute;
		width: 1px;
		height: 1px;
		margin: -1px;
		padding: 0;
		overflow: hidden;
		clip-path: inset(50%);
		white-space: nowrap;
		border: 0;
	}
	.order-list {
		margin-top: var(--space-3);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.order-list ol {
		/* The number is in the sentence itself — the contour's place in the cut order,
		   which is the thing being named. A marker beside it would number it twice. */
		list-style: none;
		margin: var(--space-2) 0 0;
		padding-left: 0;
		line-height: 1.6;
	}
	/* Too narrow for two columns: under each other, and the window scrolls. */
	@media (max-width: 760px) {
		.cp { grid-template-columns: minmax(0, 1fr); }
		.numbers { max-height: none; }
		svg { height: 45vh; }
	}
</style>
