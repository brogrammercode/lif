// Convert local approved GeoJSON, GeoJSON sequences, or extracted branch
// observations into the admin CSV format. One approved source per run.
import { createHash } from 'node:crypto';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { basename, join } from 'node:path';

const [inputFile, outputDirectory] = process.argv.slice(2);
if (!inputFile || !outputDirectory)
  throw new Error(
    'Usage: node prepare-places.mjs <approved.geojson|geojsonseq|ndjson> <output-directory>',
  );
const input = await readFile(inputFile);
if (input.length > 100_000_000)
  throw new Error('Extract a smaller city subset before converting.');
const text = input
  .toString('utf8')
  .replace(/^\uFEFF/, '')
  .trim();
const sha256 = createHash('sha256').update(input).digest('hex');
const columns = [
  'external_id',
  'name',
  'category',
  'locality',
  'address',
  'latitude',
  'longitude',
  'aliases',
];
const report = {
  input: basename(inputFile),
  sha256,
  ready: 0,
  skipped: 0,
  chunks: [],
};
const rows = [];
const seen = new Set();
const list = (value) => (Array.isArray(value) ? value : []);
const clean = (value) =>
  typeof value === 'string'
    ? value.replace(/[\u0000-\u001F\u007F]/g, ' ').trim()
    : '';
const categoryFor = (value) => {
  const key = clean(value).toLowerCase().replaceAll('_', ' ');
  if (/station|bus stop|transport|airport|rail/.test(key)) return 'station';
  if (/hospital|clinic|health|pharmacy/.test(key)) return 'hospital';
  if (/school|college|university|education/.test(key)) return 'school';
  if (/restaurant|cafe|coffee|food|bakery/.test(key)) return 'food';
  if (/market|mall/.test(key)) return 'market';
  if (/shop|store|retail/.test(key)) return 'shop';
  if (/park|tourism|museum|monument|landmark|temple/.test(key))
    return 'landmark';
  return 'other';
};
function parse() {
  if (/\.(ndjson|geojsonseq|jsonseq)$/i.test(inputFile)) {
    return text
      .split(/[\r\n\x1e]+/)
      .filter((line) => line.trim())
      .map((line) => JSON.parse(line));
  }
  const payload = JSON.parse(text);
  if (payload.type !== 'FeatureCollection' || !Array.isArray(payload.features))
    throw new Error(
      'Use a GeoJSON FeatureCollection or a supported record sequence.',
    );
  return payload.features;
}
function coordinate(value) {
  return typeof value === 'number' ||
    (typeof value === 'string' && value.trim())
    ? Number(value)
    : NaN;
}
for (const feature of parse()) {
  const field = feature.properties ?? feature;
  if (feature.geometry && feature.geometry.type !== 'Point') {
    // Approved polygon representative points can be prepared in QGIS.
    report.skipped++;
    continue;
  }
  const [longitude, latitude] = (
    feature.geometry?.coordinates ?? [field.longitude, field.latitude]
  ).map(coordinate);
  const name = clean(field.names?.primary ?? field.name);
  const primary = field.addresses?.[0];
  const locality = clean(
    primary?.locality ?? field.locality ?? field['addr:city'],
  );
  const address = clean(
    primary?.freeform ??
      field.address ??
      [
        field.street ?? field['addr:street'],
        locality,
        field.postal_code ?? field['addr:postcode'],
      ]
        .filter(Boolean)
        .join(', '),
  );
  const sourceType = clean(field['@type']);
  const sourceId = field['@id'];
  const externalId =
    sourceType && sourceId != null
      ? `osm:${sourceType}:${sourceId}`
      : String(feature.id ?? field.source_record_key ?? '').slice(0, 150);
  const aliases = [
    ...new Set(
      [
        field['name:hi'],
        field['name:en'],
        ...Object.values(field.names?.common ?? {}),
        ...list(field.aliases),
      ]
        .map(clean)
        .filter((value) => value && value !== name && value.length <= 120),
    ),
  ]
    .slice(0, 16)
    .join('|');
  const identity = externalId || `${name}/${latitude}/${longitude}`;
  if (
    !name ||
    !address ||
    name.length > 120 ||
    address.length > 250 ||
    Math.abs(latitude) > 90 ||
    Math.abs(longitude) > 180 ||
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude) ||
    seen.has(identity) ||
    [name, address, locality, externalId, aliases].some((field) =>
      /^[=+\-@]/.test(field),
    )
  ) {
    report.skipped++;
    continue;
  }
  seen.add(identity);
  const category = categoryFor(
    field.categories?.primary ??
      field.category ??
      field.amenity ??
      field.shop ??
      field.tourism ??
      field.railway,
  );
  rows.push([
    externalId,
    name,
    category,
    locality.slice(0, 100),
    address,
    latitude,
    longitude,
    aliases,
  ]);
}
const csvValue = (value) => '"' + String(value).replaceAll('"', '""') + '"';
await mkdir(outputDirectory, { recursive: true });
for (let offset = 0; offset < rows.length; offset += 250) {
  const name = `places-${String(offset / 250 + 1).padStart(3, '0')}.csv`;
  const batch = rows.slice(offset, offset + 250);
  await writeFile(
    join(outputDirectory, name),
    [
      columns.join(','),
      ...batch.map((row) => row.map(csvValue).join(',')),
      '',
    ].join('\r\n'),
    { flag: 'wx' },
  );
  report.chunks.push({ name, rows: batch.length });
}
report.ready = rows.length;
await writeFile(
  join(outputDirectory, 'summary.json'),
  JSON.stringify(report, null, 2) + '\n',
  { flag: 'wx' },
);
console.log(
  `Prepared ${report.ready} candidates across ${report.chunks.length} CSV files. ${report.skipped} need manual review.`,
);
