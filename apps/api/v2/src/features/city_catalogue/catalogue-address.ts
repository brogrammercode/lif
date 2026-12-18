const comparable = (value: string) =>
  value
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ')
    .trim();

export function catalogueAddress(
  place: { name: string; address: string; locality?: string },
  cityName?: string,
) {
  const parts = (place.address.trim() || place.locality || '')
    .split(/[,\r\n]+/)
    .map((part) => part.trim().replace(/\s+/g, ' '))
    .filter(Boolean);
  const name = comparable(place.name);
  const street = parts[0] ?? '';
  const first = comparable(street);
  const city = comparable(cityName ?? '');
  if (first !== name && !first.startsWith(`${name} `)) {
    if (street && first !== city) {
      parts[0] = `${place.name} ${street}`;
    } else {
      parts.unshift(place.name);
    }
  }
  if (cityName && parts.length === 1) {
    const firstPart = ` ${comparable(parts[0] ?? '')} `;
    if (!firstPart.includes(` ${city} `)) parts.push(cityName);
  }
  for (let index = 1; index < parts.length; index += 1) {
    const pin = parts[index] ?? '';
    const region = parts[index - 1] ?? '';
    if (/^\d{6}$/.test(pin) && /\p{L}/u.test(region)) {
      parts.splice(index - 1, 2, `${region} ${pin}`);
      break;
    }
  }
  return parts.join(', ');
}
