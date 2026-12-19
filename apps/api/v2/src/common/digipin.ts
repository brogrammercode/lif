// India Post DIGIPIN, May 2026 specification. Rows are ordered north to south.
const grid = 'FC98J327K456LMPT';
const minLatitude = 2.5;
const minLongitude = 63.5;
const span = 36;
const levels = 10;
const allowed = /^[23456789CJKLMPFT]{10}$/;

export function normalizeDigipin(input: string) {
  const value = input
    .trim()
    .replace(/^DIGIPIN(?:\s*:\s*|\s+)/i, '')
    .toUpperCase();
  // Older apps emitted 3-3-4 groups with hyphens. Accept these on paste.
  const canonical = /^[A-Z0-9]{3}\s+[A-Z0-9]{4}\s+[A-Z0-9]{3}$/.test(value)
    ? value.replace(/\s+/g, '')
    : /^[A-Z0-9]{3}-[A-Z0-9]{3}-[A-Z0-9]{4}$/.test(value)
      ? value.replaceAll('-', '')
      : value;
  return allowed.test(canonical) ? canonical : null;
}

export function encodeDigipin(latitude: number, longitude: number) {
  if (
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude) ||
    latitude < minLatitude ||
    latitude > minLatitude + span ||
    longitude < minLongitude ||
    longitude > minLongitude + span
  )
    return null;

  let south = minLatitude;
  let west = minLongitude;
  let width = span;
  let code = '';
  for (let level = 0; level < levels; level += 1) {
    width /= 4;
    const row = Math.min(3, Math.floor((latitude - south) / width));
    const column = Math.min(3, Math.floor((longitude - west) / width));
    code += grid.charAt((3 - row) * 4 + column);
    south += row * width;
    west += column * width;
  }
  return code;
}

export function decodeDigipin(input: string) {
  const code = normalizeDigipin(input);
  if (!code) return null;
  let south = minLatitude;
  let west = minLongitude;
  let width = span;
  for (const character of code) {
    width /= 4;
    const cell = grid.indexOf(character);
    south += (3 - Math.floor(cell / 4)) * width;
    west += (cell % 4) * width;
  }
  return { code, latitude: south + width / 2, longitude: west + width / 2 };
}
