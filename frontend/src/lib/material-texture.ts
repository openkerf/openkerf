/**
 * A bed that looks like the material: one tile of grain, drawn once per material and
 * repeated. Soft on purpose — a grid, a thin line and a number have to stay readable on it.
 *
 * Light and dark only; the colour is the material's own token (`--mat-…` in tokens.css), so
 * the bed and the small picture in the library are the same material.
 */
import type { MaterialLook } from './materials';

/** The width of a tile on the bed. Real grain is finer, but then it is noise at 50 %. */
export const TILE_MM = 180;
const SIDE = 512;

/** Value noise that repeats after `cx` by `cy` cells, so the tiles join without a seam. */
function noise(seed: number, cx: number, cy: number) {
	const at = (x: number, y: number) => {
		let h = (seed * 374761393 + (((x % cx) + cx) % cx) * 668265263 + (((y % cy) + cy) % cy) * 2147483647) | 0;
		h = Math.imul(h ^ (h >>> 13), 1274126177);
		return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
	};
	const ease = (t: number) => t * t * (3 - 2 * t);
	return (u: number, v: number) => {
		const x = u * cx;
		const y = v * cy;
		const [x0, y0] = [Math.floor(x), Math.floor(y)];
		const [fx, fy] = [ease(x - x0), ease(y - y0)];
		const top = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * fx;
		const low = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * fx;
		return top + (low - top) * fy - 0.5;
	};
}

/** How much lighter (above 0) or darker a spot is. */
function grain(look: MaterialLook): ((u: number, v: number) => number) | null {
	const [a, b, c, d] = [noise(1, 2, 3), noise(2, 2, 64), noise(3, 4, 230), noise(4, 230, 230)];
	switch (look) {
		case 'wood':
		case 'ply': {
			const depth = look === 'wood' ? 1 : 0.65;
			return (u, v) => {
				const bent = v + a(u, v) * 0.05;
				return depth * (b(u, bent) * 0.07 + c(u, bent) * 0.07) + d(u, v) * 0.02;
			};
		}
		case 'metal': {
			const fine = noise(5, 3, 256);
			return (u, v) => fine(u, v) * 0.09;
		}
		case 'leather':
		case 'cork': {
			const cells = noise(6, 74, 74);
			return (u, v) => cells(u, v) * (look === 'cork' ? 0.2 : 0.14) + d(u, v) * 0.06;
		}
		case 'stone': {
			const slow = noise(7, 9, 7);
			return (u, v) => slow(u, v) * 0.045 + d(u, v) * 0.08;
		}
		case 'felt': {
			const tufts = noise(8, 120, 120);
			return (u, v) => tufts(u, v) * 0.14;
		}
		case 'card':
			return (u, v) => c(v, u) * 0.05 + d(u, v) * 0.03;
		case 'mdf':
		case 'paper':
		case 'rubber':
			return (u, v) => d(u, v) * (look === 'mdf' ? 0.08 : 0.04);
		default:
			return null;
	}
}

const made = new Map<MaterialLook, string | null>();

/** The tile as a picture in black and white with see-through, or `null`: a plain surface. */
export function materialTile(look: MaterialLook): string | null {
	const known = made.get(look);
	if (known !== undefined) return known;
	const shade = grain(look);
	const canvas = shade ? document.createElement('canvas') : null;
	const pen = canvas?.getContext('2d') ?? null;
	let tile: string | null = null;
	if (shade && canvas && pen) {
		canvas.width = canvas.height = SIDE;
		const dots = pen.createImageData(SIDE, SIDE);
		for (let y = 0; y < SIDE; y++) {
			for (let x = 0; x < SIDE; x++) {
				const light = shade(x / SIDE, y / SIDE);
				const i = (y * SIDE + x) * 4;
				dots.data[i] = dots.data[i + 1] = dots.data[i + 2] = light > 0 ? 255 : 0;
				dots.data[i + 3] = Math.min(255, Math.abs(light) * 510);
			}
		}
		pen.putImageData(dots, 0, 0);
		tile = canvas.toDataURL();
	}
	made.set(look, tile);
	return tile;
}
