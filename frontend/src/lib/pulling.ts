/**
 * What a press-and-pull with a drawing tool makes: the shape gets the size you pull.
 *
 * A click without a pull is not here: that places a shape of a fixed size (`drawAt` in
 * `Canvas.svelte`).
 */
export type Spot = { x: number; y: number };
export type PullTool = 'rect' | 'circle' | 'line';

/** Below this a side is no size: the engine refuses a rectangle without a height. */
const LEAST_MM = 0.1;

export const canPull = (tool: string): tool is PullTool =>
	tool === 'rect' || tool === 'circle' || tool === 'line';

/**
 * Where the pull ends. `even` (Shift) makes the sides equal, by the longer one; a line goes in
 * steps of 45 degrees.
 */
export function pullEnd(tool: PullTool, from: Spot, to: Spot, even: boolean): Spot {
	if (!even) return to;
	const [dx, dy] = [to.x - from.x, to.y - from.y];
	if (tool === 'line') {
		const step = Math.PI / 4;
		const angle = Math.round(Math.atan2(dy, dx) / step) * step;
		// The point on that direction nearest to the pointer.
		const length = dx * Math.cos(angle) + dy * Math.sin(angle);
		return { x: from.x + length * Math.cos(angle), y: from.y + length * Math.sin(angle) };
	}
	const side = Math.max(Math.abs(dx), Math.abs(dy));
	return { x: from.x + (dx < 0 ? -side : side), y: from.y + (dy < 0 ? -side : side) };
}

export const pullBox = (from: Spot, end: Spot) => ({
	x: Math.min(from.x, end.x),
	y: Math.min(from.y, end.y),
	width: Math.abs(end.x - from.x),
	height: Math.abs(end.y - from.y)
});

/** The shape for `POST /api/design/elements`, or nothing when it has no size. */
export function pulledShape(tool: PullTool, from: Spot, end: Spot): Record<string, unknown> | null {
	const box = pullBox(from, end);
	if (tool === 'line') {
		if (Math.hypot(box.width, box.height) < LEAST_MM) return null;
		return { type: 'line', x1_mm: from.x, y1_mm: from.y, x2_mm: end.x, y2_mm: end.y };
	}
	if (box.width < LEAST_MM || box.height < LEAST_MM) return null;
	if (tool === 'rect')
		return {
			type: 'rect',
			x_mm: box.x,
			y_mm: box.y,
			width_mm: box.width,
			height_mm: box.height
		};
	return {
		type: 'ellipse',
		cx_mm: box.x + box.width / 2,
		cy_mm: box.y + box.height / 2,
		rx_mm: box.width / 2,
		ry_mm: box.height / 2
	};
}
