/**
 * Where the number of its layer stands beside a shape, in millimetres of the bed.
 *
 * Above the left corner when there is room. Two shapes with the same corner had their
 * numbers printed over each other, and a shape at the edge of the bed had its number through
 * that edge, the zero point or the size of the bed. So a number that does not fit above goes
 * inside the shape, and one whose place is taken moves aside.
 *
 * On dense work a number per shape is a cloud, and it stood through the line of the shape
 * above. So one number speaks for its neighbours of the same layer, and one that would cross
 * the outline of another shape goes inside its own.
 */
export type NumberedShape = {
	number: number | string;
	/** Left, top, right and bottom, in mm. */
	box: [number, number, number, number];
	/** Selected: this one is asked about, so it has its number whatever stands beside it. */
	chosen?: boolean;
};

/** Left, top, right, bottom. */
type Box = [number, number, number, number];

export type Room = {
	/** Millimetres per screen pixel. */
	px: number;
	/** The size of the letters, in mm. */
	size: number;
	bed: { width: number; height: number };
	/** What of the bed is on the screen: a number out of sight speaks for nobody. */
	view?: Box;
	/** What is on the bed already: the zero point. */
	taken?: Box[];
};

/** A digit of Plex Mono: 0.6 wide and 0.7 high. */
const WIDE = 0.6;
const HIGH = 0.7;
/** How often a number moves aside; past that a heap of shapes stays a heap. */
const TRIES = 8;
/** Within this many screen pixels one number is enough for a layer. */
const NEAR = 60;

const over = (a: Box, b: Box) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

/** `a` lies partly over the edge of `b`, and not wholly within it. */
const crosses = (a: Box, b: Box) =>
	over(a, b) && !(a[0] > b[0] && a[1] > b[1] && a[2] < b[2] && a[3] < b[3]);

/** The left end of the line of writing for each shape that gets a number, in their order. */
export function placeNumbers<T extends NumberedShape>(shapes: T[], room: Room): (T & { x: number; y: number })[] {
	const { px, size, bed, view = [-Infinity, -Infinity, Infinity, Infinity] } = room;
	const placed: { box: Box; number: string | null }[] = (room.taken ?? []).map((box) => ({
		box,
		number: null
	}));
	const out: (T & { x: number; y: number })[] = [];
	// The selected ones first: another one beside them makes way, not the other way round.
	const inTurn = [...shapes.filter((one) => one.chosen), ...shapes.filter((one) => !one.chosen)];
	for (const shape of inTurn) {
		if (!over(shape.box, view) && !shape.chosen) continue;
		const [x0, y0, x1, y1] = shape.box;
		const number = String(shape.number);
		const width = number.length * WIDE * size;
		const onBed = x1 > 0 && y1 > 0 && x0 < bed.width && y0 < bed.height;
		let x = x0 + 2 * px;
		let y = y0 - 3 * px;
		if (onBed) {
			x = Math.min(Math.max(x, 2 * px), bed.width - width - 2 * px);
			if (y - HIGH * size < px) {
				x += 2 * px;
				y = Math.max(y0, 0) + HIGH * size + 4 * px;
			}
		}
		const near = NEAR * px;
		if (
			!shape.chosen &&
			placed.some(
				(one) =>
					one.number === number &&
					over(one.box, [x - near, y - HIGH * size - near, x + width + near, y + near])
			)
		)
			continue;
		const boxAt = (at: number, line: number): Box => [
			at - px,
			line - HIGH * size - px,
			at + width + px,
			line + px
		];
		const above = boxAt(x, y);
		if (
			y < y0 &&
			(above[1] < view[1] || shapes.some((one) => one !== shape && crosses(above, one.box)))
		) {
			x += 2 * px;
			y = y0 + HIGH * size + 4 * px;
		}
		let at = x;
		let line = y;
		for (let i = 0; i < TRIES; i++) {
			const box = boxAt(at, line);
			// The same number in the same place is one number.
			const inTheWay = placed.find(
				(one) => over(one.box, box) && !(one.number === number && Math.abs(one.box[0] - box[0]) < px)
			);
			if (!inTheWay) {
				[x, y] = [at, line];
				break;
			}
			at = inTheWay.box[2] + 2 * px;
			// At the right edge of the bed there is no room beside it: a line lower.
			if (onBed && at + width > bed.width - 2 * px) [at, line] = [x, line + size];
		}
		// The corner with the number is out of sight: the next one says it.
		if (!shape.chosen && !over(boxAt(x, y), view)) continue;
		placed.push({ box: boxAt(x, y), number });
		out.push({ ...shape, x, y });
	}
	return out;
}
