// What the web tests start from: a browser where the welcome of the first launch (SPEC §8.12) was
// already seen, so that no test but the welcome's and the tour's own meets it.
export const WELCOME_SEEN = JSON.stringify({ state: { welcomeSeen: true }, version: 1 });
export const seenAt = (origin: string) => ({ cookies: [], origins: [{ origin, localStorage: [{ name: "szpmath", value: WELCOME_SEEN }] }] });
/** A browser that has never opened the app. */
export const FIRST_LAUNCH = { cookies: [], origins: [] };
