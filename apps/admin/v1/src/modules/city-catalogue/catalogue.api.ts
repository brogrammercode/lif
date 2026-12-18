import { apiRequest } from "../../lib/api-client";
import { parseCsvRecords } from "../../lib/csv-records";

export const cataloguePath = "/admin/city-catalogue";
export const catalogueTabs = [
  "Catalogue",
  "Imports",
  "Review",
  "Releases",
] as const;
export type CatalogueTab = (typeof catalogueTabs)[number];
export const categories = [
  "station",
  "hospital",
  "school",
  "market",
  "shop",
  "landmark",
  "food",
  "other",
];
export type City = {
  id: string;
  name: string;
  slug: string;
  version: number;
  publication_version: number;
  active_release_id: string | null;
  bounds?: [number, number, number, number];
};
export type Source = {
  name: string;
  reference: string;
  license: string;
  attribution: string;
  reuse_approved: boolean;
};
export type Point = {
  id?: string;
  name: string;
  latitude: number;
  longitude: number;
  use: "PICKUP" | "DROPOFF" | "BOTH";
  note: string;
  verified: boolean;
  evidence: string;
};
export type Place = {
  external_id?: string;
  name: string;
  address: string;
  locality: string;
  aliases: string[];
  category: string;
  latitude: number;
  longitude: number;
  min_zoom: number;
  marker_icon_url?: string | null;
  priority: number;
  precision: string;
  source: Source;
  meeting_points: Point[];
};
export type Draft = {
  id: string;
  code?: string;
  version: number;
  approved: boolean;
  suppressed: boolean;
  publication_status?:
    "LIVE" | "READY_TO_PUBLISH" | "CHANGES_PENDING" | "DRAFT";
  marker_icon_pending?: boolean;
  display_address?: string;
  data: Place;
};
export type Batch = {
  id: string;
  applied_at: string | null;
  row_count: number;
  source: Source;
};
export type BatchPreview = Pick<Batch, "id" | "applied_at"> & {
  summary: {
    total: number;
    create: number;
    update: number;
    skipped: number;
    duplicates: number;
  };
  checks: (Pick<
    Place,
    | "name"
    | "category"
    | "address"
    | "locality"
    | "aliases"
    | "latitude"
    | "longitude"
    | "external_id"
  > & {
    row: number;
    code?: string | null;
    place_id?: string;
    status: string;
  })[];
};
export type Report = {
  id: string;
  place_id: string;
  place_name: string;
  message: string;
  decision: string | null;
};
export type Release = {
  id: string;
  place_count: number;
  reason: string;
  created_at: string;
};
export type Preview = Pick<
  City,
  "version" | "publication_version" | "active_release_id"
> & {
  draft_count: number;
  approved_count: number;
  published_count: number;
};
export const emptySource: Source = {
  name: "",
  reference: "",
  license: "",
  attribution: "",
  reuse_approved: false,
};
export function writeCatalogue<T>(
  path: string,
  value?: unknown,
  method = "POST",
  options?: { signal?: AbortSignal; timeoutMs?: number },
) {
  return apiRequest<T>(cataloguePath + path, {
    method,
    data: value,
    ...options,
  });
}

export function readPlacesCsv(text: string) {
  const records = parseCsvRecords(text);
  const header = records.shift()?.cells.map((cell) => cell.toLowerCase()) ?? [];
  const required = ["name", "category", "address", "latitude", "longitude"];
  if (
    new Set(header).size !== header.length ||
    required.some((key) => !header.includes(key))
  )
    throw new Error(
      "Use unique headers including name, category, address, latitude and longitude.",
    );
  if (!records.length || records.length > 250)
    throw new Error("Choose a CSV with 1–250 places.");
  return records.map(({ cells, line }) => {
    const row = Object.fromEntries(
      header.map((key, i) => [key, cells[i] ?? ""]),
    );
    const latitude = Number(row.latitude),
      longitude = Number(row.longitude);
    const code = row.code?.toUpperCase();
    const aliases =
      row.aliases
        ?.split("|")
        .map((value) => value.trim())
        .filter(Boolean) ?? [];
    const category =
      row.category?.toLowerCase() === "railway_station"
        ? "station"
        : row.category?.toLowerCase();
    if (
      cells.length !== header.length ||
      !row.name ||
      !row.address ||
      !row.latitude ||
      !row.longitude ||
      row.name.length > 120 ||
      row.address.length > 250 ||
      (row.locality?.length ?? 0) > 100 ||
      (row.external_id?.length ?? 0) > 150 ||
      aliases.length > 16 ||
      aliases.some((value) => value.length > 120) ||
      !Number.isFinite(latitude) ||
      !Number.isFinite(longitude) ||
      Math.abs(latitude) > 90 ||
      Math.abs(longitude) > 180 ||
      !category ||
      !categories.includes(category)
    )
      throw new Error(
        `Check the name, category, address and coordinates on CSV line ${line}.`,
      );
    if (code && !/^L[1-9][0-9]{0,18}$/.test(code))
      throw new Error(`Use a place code like L1 on CSV line ${line}.`);
    if ((row.place_id?.length ?? 0) > 100)
      throw new Error(`Use an existing place ID on CSV line ${line}.`);
    return {
      line,
      code: code || undefined,
      place_id: row.place_id || undefined,
      external_id: row.external_id || undefined,
      name: row.name,
      category,
      address: row.address,
      locality: row.locality ?? "",
      aliases,
      latitude,
      longitude,
    };
  });
}

export const placesSampleCsv =
  [
    "name,category,address,locality,latitude,longitude,aliases,external_id,code,place_id",
    'Example Market,market,"12 Market Road, Barari, Bhagalpur, Bihar 812003",Barari,25.2450,86.9840,Demo Bazaar,sample-market,,',
    'Example Clinic,hospital,"8 River Road, Barari, Bhagalpur, Bihar 812003",Barari,25.2460,86.9910,Demo Clinic,sample-clinic,,',
  ].join("\r\n") + "\r\n";
