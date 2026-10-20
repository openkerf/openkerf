/**
 * Reading a Ruida controller: the files it keeps and the values it holds. Read-only.
 *
 * The routes are `GET /api/controller/{identity,parameters,files,backup}`
 * (`api/openkerf_api/controller.py`), the address table `api/openkerf_api/ruida/memory.py`.
 * Nothing here writes, deletes or starts anything: a stored file is started on the
 * machine's own panel. Two surfaces read through this file — the "On the machine" window
 * and the machine-setup page — so the rules about what a value means are written once.
 *
 * **Reading talks to the machine.** Every call here is a burst of questions on the UDP
 * line, which holds that line for its length and is refused while a job, an upload or a
 * move holds it. So nothing in this file polls; a surface reads when it is opened or when
 * somebody presses its button.
 *
 * **Units are honest.** A value whose unit is certain (`unit_certain`) is converted for a
 * reader — µm to mm, µm/s to mm/s. One that is not is shown as the controller's own number
 * with a marker, because a power limit that might be per cent or per mille is exactly the
 * number a converted display would get wrong by a factor of ten.
 *
 * Plain TypeScript with the core `t` (not the reactive one), like `api.ts`, so
 * `tests/controller.test.ts` runs it under `node --test`.
 */
import { apiError, locale, number, t, type MessageKey } from './i18n/core.ts';
import { nameFrom } from './saving.ts';

/** Why one item has no value. The API's words; `missingReason` says them. */
export type Missing = 'unanswered' | 'skipped' | 'deadline' | 'unreadable';

/** The second-client warning a read may carry (`controller.secondClient`). */
export type ReadWarning = {
	code: string;
	message: string;
	unanswered: number;
	asked: number;
};

/** What every successful read answer carries besides its payload. */
export type ReadStamp = {
	asked: number;
	answered: number;
	unanswered: number;
	seconds: number;
	read_at: string;
	warning: ReadWarning | null;
};

export type ControllerParameter = {
	key: string;
	group: string;
	label: string;
	address: string;
	wire: string;
	decoder: 'u35' | 's35' | 'hex' | 'string';
	raw: number | null;
	value: number | string | null;
	unit: string | null;
	unit_certain: boolean;
	unit_candidates: string[];
	confidence: 'verified' | 'names-agree';
	access: string;
	missing: Missing | null;
};

export type ControllerIdentity = {
	card_id: number | null;
	card_id_hex: string | null;
	model: string | null;
	firmware: string | null;
	missing: { card_id: Missing | null; firmware: Missing | null };
};

export type StoredFile = {
	number: number;
	name: string | null;
	run_time_raw: number | null;
	missing: { name: Missing | null; run_time: Missing | null };
};

export type StoredFiles = {
	count: number | null;
	missing: Missing | null;
	truncated: boolean;
	cap: number;
	run_time_unit_candidates: string[];
	run_time_unit_certain: boolean;
	files: StoredFile[];
};

export type IdentityAnswer = ReadStamp & { identity: ControllerIdentity };
export type ParametersAnswer = ReadStamp & { parameters: ControllerParameter[] };
export type FilesAnswer = ReadStamp & { files: StoredFiles };

/** A read either answers or says, in one sentence in the reader's language, why not. */
export type Read<T> = { ok: true; answer: T } | { ok: false; refusal: string; tone: 'warn' | 'danger' };

/**
 * How loud a refusal is. A line that is busy, or not connected yet, is a state you wait
 * out or fix with one press: amber. A line that failed under the read, or anything we
 * have no code for, is red.
 */
export function refusalTone(code: string | null): 'warn' | 'danger' {
	if (!code) return 'danger';
	return /^controller\.(busy\w*|notConnected)$/.test(code) ? 'warn' : 'danger';
}

// ─── Words ───────────────────────────────────────────────────────────────────

/**
 * The label of every readable entry in `ruida/memory.py`, by its key.
 *
 * Written out rather than composed (`controller.param.${key}`), so a typo is a type
 * error and `i18n.test.ts` sees each key used. `tests/controller.test.ts` reads the
 * keys out of `memory.py` and refuses one this map does not have.
 */
export const PARAMETER_LABEL: Record<string, MessageKey> = {
	card_id: 'controller.param.cardId',
	firmware: 'controller.param.firmware',
	'work.x_range': 'controller.param.work.xRange',
	'work.y_range': 'controller.param.work.yRange',
	'work.z_range': 'controller.param.work.zRange',
	'work.u_range': 'controller.param.work.uRange',
	'x.control': 'controller.param.x.control',
	'x.step_length': 'controller.param.x.stepLength',
	'x.max_speed': 'controller.param.x.maxSpeed',
	'x.start_speed': 'controller.param.x.startSpeed',
	'x.max_acceleration': 'controller.param.x.maxAcceleration',
	'x.jog_start_speed': 'controller.param.x.jogStartSpeed',
	'x.jog_acceleration': 'controller.param.x.jogAcceleration',
	'x.emergency_deceleration': 'controller.param.x.emergencyDeceleration',
	'x.home_offset': 'controller.param.x.homeOffset',
	'x.backlash': 'controller.param.x.backlash',
	'y.control': 'controller.param.y.control',
	'y.step_length': 'controller.param.y.stepLength',
	'y.max_speed': 'controller.param.y.maxSpeed',
	'y.start_speed': 'controller.param.y.startSpeed',
	'y.max_acceleration': 'controller.param.y.maxAcceleration',
	'y.jog_start_speed': 'controller.param.y.jogStartSpeed',
	'y.jog_acceleration': 'controller.param.y.jogAcceleration',
	'y.emergency_deceleration': 'controller.param.y.emergencyDeceleration',
	'y.home_offset': 'controller.param.y.homeOffset',
	'y.backlash': 'controller.param.y.backlash',
	'z.control': 'controller.param.z.control',
	'z.step_length': 'controller.param.z.stepLength',
	'z.max_speed': 'controller.param.z.maxSpeed',
	'z.start_speed': 'controller.param.z.startSpeed',
	'z.max_acceleration': 'controller.param.z.maxAcceleration',
	'z.jog_start_speed': 'controller.param.z.jogStartSpeed',
	'z.jog_acceleration': 'controller.param.z.jogAcceleration',
	'z.emergency_deceleration': 'controller.param.z.emergencyDeceleration',
	'z.home_offset': 'controller.param.z.homeOffset',
	'z.backlash': 'controller.param.z.backlash',
	'u.control': 'controller.param.u.control',
	'u.step_length': 'controller.param.u.stepLength',
	'u.max_speed': 'controller.param.u.maxSpeed',
	'u.start_speed': 'controller.param.u.startSpeed',
	'u.max_acceleration': 'controller.param.u.maxAcceleration',
	'u.jog_start_speed': 'controller.param.u.jogStartSpeed',
	'u.jog_acceleration': 'controller.param.u.jogAcceleration',
	'u.emergency_deceleration': 'controller.param.u.emergencyDeceleration',
	'u.home_offset': 'controller.param.u.homeOffset',
	'u.backlash': 'controller.param.u.backlash',
	'laser1.pwm_frequency': 'controller.param.laser1.pwmFrequency',
	'laser1.min_power': 'controller.param.laser1.minPower',
	'laser1.max_power': 'controller.param.laser1.maxPower',
	'laser2.pwm_frequency': 'controller.param.laser2.pwmFrequency',
	'laser2.min_power': 'controller.param.laser2.minPower',
	'laser2.max_power': 'controller.param.laser2.maxPower',
	'motion.idle_speed': 'controller.param.motion.idleSpeed',
	'motion.home_speed': 'controller.param.motion.homeSpeed',
	'motion.idle_acceleration': 'controller.param.motion.idleAcceleration',
	'user.focus_depth': 'controller.param.user.focusDepth',
	'user.jog_distance': 'controller.param.user.jogDistance',
	'user.panel_fast_speed': 'controller.param.user.panelFastSpeed',
	'user.panel_slow_speed': 'controller.param.user.panelSlowSpeed',
	'user.system_settings': 'controller.param.user.systemSettings',
	'rotary.enabled': 'controller.param.rotary.enabled',
	'rotary.pulses': 'controller.param.rotary.pulses',
	'rotary.diameter': 'controller.param.rotary.diameter',
	'count.open_time': 'controller.param.count.openTime',
	'count.work_time': 'controller.param.count.workTime',
	'count.work_count': 'controller.param.count.workCount',
	'count.previous_work_time': 'controller.param.count.previousWorkTime',
	'count.laser_time': 'controller.param.count.laserTime',
	'count.x_travel': 'controller.param.count.xTravel',
	'count.y_travel': 'controller.param.count.yTravel'
};

/** The groups, in the order `memory.GROUPS` gives them, with their headings. */
export const GROUPS: { id: string; label: MessageKey; folded: boolean }[] = [
	{ id: 'work_area', label: 'controller.group.workArea', folded: false },
	{ id: 'laser_1', label: 'controller.group.laser1', folded: false },
	{ id: 'motion', label: 'controller.group.motion', folded: false },
	{ id: 'user', label: 'controller.group.user', folded: false },
	{ id: 'counters', label: 'controller.group.counters', folded: false },
	// Ten rows each, set once by whoever built the machine: behind a fold so the page
	// stays one you can scan, and in the table's own order inside it.
	{ id: 'axis_x', label: 'controller.group.axisX', folded: true },
	{ id: 'axis_y', label: 'controller.group.axisY', folded: true },
	{ id: 'axis_z', label: 'controller.group.axisZ', folded: true },
	{ id: 'axis_u', label: 'controller.group.axisU', folded: true },
	{ id: 'laser_2', label: 'controller.group.laser2', folded: true },
	{ id: 'rotary', label: 'controller.group.rotary', folded: true }
];

/** The label of a parameter in the reader's language; the API's English if unknown. */
export function parameterLabel(parameter: Pick<ControllerParameter, 'key' | 'label'>): string {
	const key = PARAMETER_LABEL[parameter.key];
	return key ? t(key) : parameter.label;
}

const MISSING_SHORT: Record<Missing, MessageKey> = {
	unanswered: 'controller.missing.unanswered',
	skipped: 'controller.missing.skipped',
	deadline: 'controller.missing.deadline',
	unreadable: 'controller.missing.unreadable'
};
const MISSING_LONG: Record<Missing, MessageKey> = {
	unanswered: 'controller.missing.unanswered.why',
	skipped: 'controller.missing.skipped.why',
	deadline: 'controller.missing.deadline.why',
	unreadable: 'controller.missing.unreadable.why'
};

/** Why an item has no value: a short word for the row and a sentence for its tooltip. */
export function missingReason(reason: string | null | undefined): { short: string; long: string } {
	const known = (reason ?? 'unanswered') as Missing;
	const short = MISSING_SHORT[known] ?? MISSING_SHORT.unanswered;
	const long = MISSING_LONG[known] ?? MISSING_LONG.unanswered;
	return { short: t(short), long: t(long) };
}

/** The second-client warning in the reader's language, with its two numbers. */
export function warningText(warning: ReadWarning | null | undefined): string | null {
	if (!warning) return null;
	if (warning.code !== 'controller.secondClient') return warning.message;
	return t('controller.warning.secondClient', {
		unanswered: number(warning.unanswered),
		asked: number(warning.asked)
	});
}

/** When a read was taken: date and time to the second, so a second read shows it moved. */
export function readAt(iso: string | null | undefined): string {
	if (!iso) return '—';
	const when = new Date(iso);
	if (Number.isNaN(when.getTime())) return iso;
	return new Intl.DateTimeFormat(locale(), { dateStyle: 'medium', timeStyle: 'medium' }).format(when);
}

// ─── Values ──────────────────────────────────────────────────────────────────

/**
 * What a row shows for a value.
 *
 * `text` is the number in the reader's notation, `unit` the unit beside it (empty for a
 * count, a bit field or a name), `measured` false when the unit is a candidate nobody has
 * checked on a controller — then `text` is the controller's own integer, not converted,
 * and `candidates` lists what it might be counting in.
 */
export type Shown = {
	text: string;
	unit: string;
	measured: boolean;
	candidates: string[];
	missing: Missing | null;
};

/** A certain unit, converted for somebody at a laser: factor and the unit they read. */
const CONVERT: Record<string, { factor: number; unit: string; decimals: number }> = {
	'µm': { factor: 1 / 1000, unit: 'mm', decimals: 3 },
	'µm/s': { factor: 1 / 1000, unit: 'mm/s', decimals: 1 },
	'µm/s²': { factor: 1 / 1000, unit: 'mm/s²', decimals: 1 }
};

export function shownValue(
	parameter: Pick<
		ControllerParameter,
		'decoder' | 'raw' | 'value' | 'unit' | 'unit_certain' | 'unit_candidates' | 'missing'
	>
): Shown {
	const base = { unit: '', measured: true, candidates: [] as string[], missing: null };
	if (parameter.missing || parameter.value === null || parameter.value === undefined) {
		return { ...base, text: '—', missing: parameter.missing ?? 'unanswered' };
	}
	// A bit field, a hex id or a version string is shown as it came: its bits mean
	// nothing a conversion could improve, and a name is the controller's own text.
	if (parameter.decoder === 'hex' || parameter.decoder === 'string' || typeof parameter.value !== 'number') {
		return { ...base, text: String(parameter.value) };
	}
	const value = parameter.value;
	if (!parameter.unit_certain) {
		return {
			...base,
			text: number(parameter.raw ?? value, 0),
			measured: false,
			candidates: parameter.unit_candidates ?? []
		};
	}
	const unit = parameter.unit ?? '';
	const convert = CONVERT[unit];
	if (convert) return { ...base, text: upTo(value * convert.factor, convert.decimals), unit: convert.unit };
	if (unit === 's') return { ...base, text: duration(value) };
	// "count" is a number of things and carries no unit word.
	if (unit === 'count' || unit === '') return { ...base, text: number(value, 0) };
	return { ...base, text: number(value), unit };
}

/** A number with at most `decimals` places and no trailing zeros: 320 mm, 0.05 mm. */
function upTo(value: number, decimals: number): string {
	return new Intl.NumberFormat(locale(), { maximumFractionDigits: decimals }).format(value);
}

/** Seconds as hours and minutes, through `Intl` — a counter of 3.4 million seconds is 944 h. */
export function duration(seconds: number): string {
	if (!Number.isFinite(seconds)) return '—';
	const hours = Math.floor(seconds / 3600);
	const minutes = Math.floor((seconds % 3600) / 60);
	const unit = (value: number, which: 'hour' | 'minute') =>
		new Intl.NumberFormat(locale(), { style: 'unit', unit: which, unitDisplay: 'short' }).format(value);
	if (hours === 0 && minutes === 0)
		return new Intl.NumberFormat(locale(), { style: 'unit', unit: 'second', unitDisplay: 'short' }).format(Math.round(seconds));
	if (hours === 0) return unit(minutes, 'minute');
	return `${unit(hours, 'hour')} ${unit(minutes, 'minute')}`;
}

// ─── Gate ────────────────────────────────────────────────────────────────────

/** What a surface needs to know to offer a controller read. */
export type ControllerGate = {
	/** `capabilities.controller.files` / `.parameters`: true exactly for a Ruida. */
	ruida: boolean;
	/** Is the Ruida's line connected (`device.connection.state`)? */
	connected: boolean;
};

/**
 * Why a controller read cannot be asked for now, or nothing.
 *
 * One rule for the tool rail, the canvas menu and the setup page. The order: no Ruida
 * outranks everything (there is no controller to read), then the token — a read holds
 * the machine's line, so it sits behind the same guard as a write — then the line.
 */
export function controllerRefusal(
	gate: ControllerGate | undefined,
	may: boolean,
	offline = false
): string | undefined {
	if (offline) return t('transport.noServer');
	if (!gate?.ruida) return t('reason.controller.notRuida');
	if (!may) return t('reason.needsToken');
	if (!gate.connected) return t('reason.controller.notConnected');
	return undefined;
}

// ─── Reading ─────────────────────────────────────────────────────────────────

function headers(token: string): Record<string, string> {
	return token ? { Authorization: `Bearer ${token}` } : {};
}

async function refusal(response: Response): Promise<string> {
	let detail: string | null = null;
	try {
		const body = await response.json();
		detail = typeof body?.detail === 'string' ? body.detail : null;
	} catch {
		detail = null;
	}
	return apiError(response, detail);
}

/** One read; never throws. A refusal comes back as its sentence. */
export async function readController<T>(
	what: 'identity' | 'parameters' | 'files',
	token: string,
	fetcher: typeof fetch = fetch
): Promise<Read<T>> {
	try {
		const response = await fetcher(`/api/controller/${what}`, { headers: headers(token) });
		if (!response.ok)
			return {
				ok: false,
				refusal: await refusal(response),
				tone: refusalTone(response.headers.get('X-OpenKerf-Error'))
			};
		return { ok: true, answer: (await response.json()) as T };
	} catch {
		return { ok: false, refusal: t('controller.unreachable'), tone: 'danger' };
	}
}

/**
 * Fetch the backup with the token and save it under the server's name.
 *
 * Not an `<a href download>`: off loopback the route asks for the token, and a link
 * cannot carry a header. The answer is the file name it was saved under, or the
 * refusal in the reader's language.
 */
export async function downloadBackup(
	token: string
): Promise<{ ok: true; name: string } | { ok: false; refusal: string; tone: 'warn' | 'danger' }> {
	try {
		const response = await fetch('/api/controller/backup', { headers: headers(token) });
		if (!response.ok)
			return {
				ok: false,
				refusal: await refusal(response),
				tone: refusalTone(response.headers.get('X-OpenKerf-Error'))
			};
		const blob = await response.blob();
		const name = nameFrom(response.headers.get('content-disposition')) ?? 'ruida-backup.json';
		const address = URL.createObjectURL(blob);
		const anchor = document.createElement('a');
		anchor.href = address;
		anchor.download = name;
		document.body.appendChild(anchor);
		anchor.click();
		anchor.remove();
		// Not revoked at once: Safari only starts the download after the click (saving.ts).
		setTimeout(() => URL.revokeObjectURL(address), 60_000);
		return { ok: true, name };
	} catch {
		return { ok: false, refusal: t('controller.unreachable'), tone: 'danger' };
	}
}
