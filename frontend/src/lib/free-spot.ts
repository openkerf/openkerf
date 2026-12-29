/**
 * A place on the sheet where nothing lies yet: the topmost, and there the leftmost.
 *
 * A test grid was drawn over what was already on the bed, and both would have burned.
 */
export type Box = { x: number; y: number; width: number; height: number };

const STEP_MM = 5;
/** Air around what is there already. */
const GAP_MM = 2;

export const overlaps = (a: Box, b: Box, gap = 0) =>
	a.x < b.x + b.width + gap &&
	b.x - gap < a.x + a.width &&
	a.y < b.y + b.height + gap &&
	b.y - gap < a.y + a.height;

export function freeSpot(
	size: { width: number; height: number },
	taken: Box[],
	room: { width: number; height: number }
): { x: number; y: number } | null {
	// Away from the edge of the sheet when that fits, and against it when it does not.
	for (const edge of [STEP_MM, 0])
		for (let y = edge; y + size.height <= room.height - edge; y += STEP_MM)
			for (let x = edge; x + size.width <= room.width - edge; ) {
				// Named one by one: a box somebody passes as the size has an x and y of its own.
				const here = { x, y, width: size.width, height: size.height };
				const hit = taken.find((one) => overlaps(here, one, GAP_MM));
				if (!hit) return { x, y };
				// Past what is in the way, in one go: a bed with 800 shapes is no slower for it.
				x = Math.max(x + STEP_MM, Math.ceil((hit.x + hit.width + GAP_MM) / STEP_MM) * STEP_MM);
			}
	return null;
}
