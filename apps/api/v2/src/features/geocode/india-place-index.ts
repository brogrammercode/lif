import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { Logger } from '@nestjs/common';
import type { SearchInput } from './dto/geocode.dto.js';

type PlaceRow = [
  name: string,
  aliases: string[],
  district: string,
  state: string,
  latitude: number,
  longitude: number,
  population: number,
  code: string,
];

type IndexedPlace = {
  row: PlaceRow;
  names: string[];
  words: string[];
};

const logger = new Logger('IndiaPlaceIndex');
let index: Map<string, IndexedPlace[]> | undefined;

function normalize(value: string) {
  return value
    .normalize('NFKD')
    .replace(/(\p{Script=Latin})\p{M}+/gu, '$1')
    .normalize('NFC')
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ')
    .trim();
}

function readSnapshot() {
  try {
    return readFileSync(
      new URL('./data/india-places.json.gz', import.meta.url),
    );
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw error;
    // The tsc test build does not copy Nest assets.
    return readFileSync(
      new URL(
        '../../../../src/features/geocode/data/india-places.json.gz',
        import.meta.url,
      ),
    );
  }
}

function buildIndex() {
  const result = new Map<string, IndexedPlace[]>();
  try {
    const snapshot = JSON.parse(
      gunzipSync(readSnapshot()).toString('utf8'),
    ) as {
      places: PlaceRow[];
    };
    for (const row of snapshot.places) {
      const [name, aliases, district, state, , , , code] = row;
      const names = [name, ...aliases].map(normalize);
      const context = [normalize(district), normalize(state), 'india'];
      if (code === 'RSTN' || code === 'RSTP')
        context.push('railway railroad station junction');
      if (code === 'AIRP') context.push('airport');
      const words = [
        ...new Set([...names, ...context].flatMap((value) => value.split(' '))),
      ];
      const prefixes = new Set(
        names
          .flatMap((value) => value.split(' '))
          .filter((word) => word.length >= 3)
          .map((word) => word.slice(0, 3)),
      );
      const entry = { row, names, words };
      for (const prefix of prefixes) {
        const bucket = result.get(prefix);
        if (bucket) bucket.push(entry);
        else result.set(prefix, [entry]);
      }
    }
  } catch {
    logger.error('Could not load the bundled India place index.');
  }
  return result;
}

export function searchIndiaPlaces(input: SearchInput) {
  const query = normalize(input.q);
  const terms = query.split(' ');
  const prefixes = terms
    .filter((word) => word.length >= 3)
    .map((word) => word.slice(0, 3));
  if (!prefixes.length) return [];

  const placeIndex = (index ??= buildIndex());
  const candidates = new Set(
    prefixes.flatMap((prefix) => placeIndex.get(prefix) ?? []),
  );
  const { latitude: anchorLatitude, longitude: anchorLongitude } = input;
  const longitudeScale = Math.cos(((anchorLatitude ?? 0) * Math.PI) / 180);
  const ranked = [];
  for (const { row, names, words } of candidates) {
    const [, , , , latitude, longitude, population] = row;
    const rank = names.includes(query)
      ? 0
      : names.some((name) => name.startsWith(query))
        ? 1
        : 2;
    if (
      rank === 2 &&
      !terms.every((term) => words.some((word) => word.startsWith(term)))
    )
      continue;
    const distance =
      anchorLatitude !== undefined && anchorLongitude !== undefined
        ? (latitude - anchorLatitude) ** 2 +
          ((longitude - anchorLongitude) * longitudeScale) ** 2
        : 0;
    ranked.push({ row, rank, distance, population });
  }
  ranked.sort(
    (a, b) =>
      a.rank - b.rank || a.distance - b.distance || b.population - a.population,
  );

  return ranked.slice(0, input.limit).map(({ row }) => {
    const [name, , district, state, latitude, longitude, , code] = row;
    const rail = code === 'RSTN' || code === 'RSTP';
    const suffix = rail
      ? 'Railway Station'
      : code === 'ADM2'
        ? 'District'
        : code === 'ADM3'
          ? 'Subdistrict'
          : '';
    const label =
      suffix && !/\b(station|halt|junction|district|subdistrict)\b/i.test(name)
        ? `${name} ${suffix}`
        : name;
    const seen = new Set<string>();
    const parts = [label, district, state, 'India'].filter((part) => {
      const key = normalize(part);
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
    return {
      name: label,
      display_name: parts.join(', '),
      lat: String(latitude),
      lon: String(longitude),
      attribution: 'GeoNames',
    };
  });
}
