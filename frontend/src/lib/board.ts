/** How a board looks when it is burned, for the two places that draw one. */

type Square = { speed_mm_s: number; power_percent: number; interval_mm?: number | null };

/**
 * How heavily each square burns, from 0.12 to 1: much power, low speed and a small interval
 * give the deepest burn. That is not physics but a readable gradient.
 *
 * Logarithmic and then stretched over the whole range: across a grid the ratio quickly
 * spans a factor of ten, and linearly only the top row then stays visibly dark.
 */
export function shades<T extends Square>(cells: T[]): (cell: T) => number {
	const scores = cells.map(heaviness);
	const low = Math.min(...scores);
	const high = Math.max(...scores);
	const range = high > low ? high - low : 1;
	// Not all the way to zero: even the lightest square is a cut in wood.
	return (cell) => Math.max(0, Math.min(1, 0.12 + (0.88 * (heaviness(cell) - low)) / range));
}

export function heaviness(cell: Square): number {
	// An empty interval counts as 1: then the factor drops out instead of pulling the
	// whole scale to zero.
	const interval = Math.max(0.001, cell.interval_mm ?? 1);
	return Math.log(cell.power_percent / Math.max(0.001, cell.speed_mm_s * interval));
}
