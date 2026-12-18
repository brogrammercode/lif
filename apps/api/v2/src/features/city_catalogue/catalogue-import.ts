import type { z } from 'zod';
import type { importInput, PlaceInput } from './dto/catalogue.dto.js';

export type ImportInput = z.output<typeof importInput>;
export type ImportCandidate = PlaceInput & {
  place_id?: string;
  code?: string;
  line?: number;
  target_version?: number | null;
};
type StoredPlace = PlaceInput & { marker_icon_url?: string | null };

export type ImportMatch = {
  inside: boolean;
  duplicate: boolean;
  target_id: string | null;
  target_code: string | null;
  target_version: number | null;
  target_data: StoredPlace | null;
  earlier_duplicates: number[];
};

export function planCatalogueImport(
  candidates: ImportCandidate[],
  matches: ImportMatch[],
) {
  const accepted = new Set<number>();
  const targets = new Set<string>();
  const inserts: PlaceInput[] = [];
  const updates: { id: string; data: StoredPlace }[] = [];
  const checks = candidates.map((candidate, index) => {
    const { code, place_id, line, target_version, ...place } = candidate;
    const match = matches[index]!;
    const target = match.target_id;
    let status: string;
    if (!match.inside) status = 'OUTSIDE_CITY';
    else if ((code || place_id) && !target) status = 'IDENTITY_NOT_FOUND';
    else if (
      target &&
      target_version !== undefined &&
      target_version !== match.target_version
    )
      status = 'TARGET_CHANGED';
    else if (
      match.duplicate ||
      (target && targets.has(target)) ||
      match.earlier_duplicates.some((row) => accepted.has(row))
    )
      status = 'DUPLICATE';
    else if (target && match.target_data) {
      const existing = match.target_data;
      const fields = {
        name: place.name,
        address: place.address,
        category: place.category,
        latitude: place.latitude,
        longitude: place.longitude,
        locality: place.locality,
        aliases: place.aliases,
        external_id: place.external_id ?? existing.external_id,
      };
      status = Object.entries(fields).every(
        ([key, value]) =>
          JSON.stringify(value) ===
          JSON.stringify(existing[key as keyof StoredPlace]),
      )
        ? 'UNCHANGED'
        : 'UPDATE';
      if (status === 'UPDATE')
        updates.push({
          id: target,
          data: { ...existing, ...fields, source: place.source },
        });
      targets.add(target);
      accepted.add(index + 1);
    } else {
      status = 'READY';
      inserts.push(place);
      accepted.add(index + 1);
    }
    return {
      row: line ?? index + 2,
      name: place.name,
      category: place.category,
      address: place.address,
      locality: place.locality,
      aliases: place.aliases,
      latitude: place.latitude,
      longitude: place.longitude,
      external_id: place.external_id,
      code: target ? match.target_code : code,
      place_id,
      status,
    };
  });
  const summary = {
    total: checks.length,
    create: inserts.length,
    update: updates.length,
    skipped: checks.length - inserts.length - updates.length,
    duplicates: checks.filter((row) => row.status === 'DUPLICATE').length,
  };
  return {
    inserts,
    updates,
    preview: { summary, checks: checks.slice(0, 10) },
  };
}

export type ImportPreview = ReturnType<typeof planCatalogueImport>['preview'];
