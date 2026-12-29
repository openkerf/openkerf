/**
 * Fetch a file and offer it as a download — and only come back when it is there.
 *
 * Not an ordinary `<a href download>`: then a refusal of the API is a file with an error
 * in it, and the app never hears of it. The name comes from `Content-Disposition`, so the
 * API decides it.
 */

export async function saveFile(url: string, defaultName: string): Promise<boolean> {
	try {
		const response = await fetch(url);
		if (!response.ok) return false;
		const blob = await response.blob();
		const name = nameFrom(response.headers.get('content-disposition')) ?? defaultName;
		const address = URL.createObjectURL(blob);
		const anchor = document.createElement('a');
		anchor.href = address;
		anchor.download = name;
		document.body.appendChild(anchor);
		anchor.click();
		anchor.remove();
		// Do not revoke it at once: Safari only starts the download *after* the click.
		setTimeout(() => URL.revokeObjectURL(address), 60_000);
		return true;
	} catch {
		return false;
	}
}

/** The file name the server chose, from `Content-Disposition`. */
export function nameFrom(header: string | null): string | null {
	if (!header) return null;
	const star = /filename\*=UTF-8''([^;]+)/i.exec(header);
	if (star) return decodeURIComponent(star[1].trim());
	const plain = /filename="?([^";]+)"?/i.exec(header);
	return plain ? plain[1].trim() : null;
}
