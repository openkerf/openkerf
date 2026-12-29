import { t } from './i18n/core.ts';

/** What the server calls a sheet nobody named (`sheets.DEFAULT_SHEET_NAME`). */
const UNNAMED = /^Sheet (\d+)$/;

/**
 * The name of a sheet, wherever a sheet is named.
 *
 * The same rule as `layerLabel`: a sheet nobody named carries the server's English
 * "Sheet 1", which stood between Dutch words as if somebody had typed it. On screen it
 * is called in the reader's language; what is stored stays as it is.
 */
export function sheetLabel(name: string): string {
	const n = UNNAMED.exec(name)?.[1];
	return n ? t('sheets.unnamed', { n }) : name;
}
