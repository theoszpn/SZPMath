// What the web tests start from: a browser where the guided tour of the first launch (SPEC §8.12)
// was already seen, so that no test but the tour's own meets the welcome.
export const TOUR_SEEN = JSON.stringify({ state: { tourSeen: true }, version: 1 });
export const seenAt = (origin: string) => ({ cookies: [], origins: [{ origin, localStorage: [{ name: "szpmath", value: TOUR_SEEN }] }] });
/** A browser that has never opened the app. */
export const FIRST_LAUNCH = { cookies: [], origins: [] };
