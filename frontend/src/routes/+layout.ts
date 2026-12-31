// A static build, no SSR: the app talks to the API layer from the browser.
import { takeCode } from '$lib/access';

export const prerender = true;
export const ssr = false;

// Before any page reads the code, and again when the same tab scans a second time.
if (typeof window !== 'undefined') {
	takeCode();
	window.addEventListener('hashchange', () => {
		if (takeCode()) window.location.reload();
	});
}
