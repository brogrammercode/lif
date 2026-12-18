import { useId, useState, type ReactNode } from "react";
import { InlineError } from "../../components/feedback/StateCard";
import {
  AdminMap,
  boundaryRings,
  boundaryView,
  type MapBoundary,
  type MapPoint,
} from "../../components/ui/AdminMap";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { EditorSection } from "../../components/ui/EditorSection";
import { Field } from "../../components/ui/Field";
import { FileUpload } from "../../components/ui/FileUpload";
import { Icon } from "../../components/ui/Icon";
import { ImageUpload } from "../../components/ui/ImageUpload";
import { MapLocationField } from "../../components/ui/MapLocationField";
import { useAdminSave } from "../../lib/useAdminResource";
import { useImageUpload } from "../../lib/useImageUpload";
import {
  categories,
  emptySource,
  placesSampleCsv,
  readPlacesCsv,
  writeCatalogue,
  type BatchPreview,
  type Draft,
  type Place,
  type Point,
  type Source,
} from "./catalogue.api";

export function TextField({
  label,
  value,
  change,
  required = true,
  type = "text",
  min,
  max,
  step,
  hint,
}: {
  label: string;
  value: string;
  change: (value: string) => void;
  required?: boolean;
  type?: string;
  min?: number;
  max?: number;
  step?: number;
  hint?: string;
}) {
  const id = useId();
  return (
    <Field id={id} label={label} hint={hint}>
      <input
        id={id}
        className="field"
        type={type}
        step={type === "number" ? (step ?? "any") : undefined}
        min={min}
        max={max}
        value={value}
        required={required}
        onChange={(event) => change(event.target.value)}
      />
    </Field>
  );
}

const catalogueSources = [
  "1More field survey",
  "Government or municipal dataset",
  "Venue or transport operator",
  "OpenStreetMap",
  "GeoNames",
  "Other",
];

function SourceFields({
  value,
  change,
}: {
  value: Source;
  change: (s: Source) => void;
}) {
  const id = useId();
  const optionalFields = [
    ["reference", "Source URL or survey reference"],
    ["license", "License or permission"],
    ["attribution", "Public attribution"],
  ] as const;
  return (
    <EditorSection title="Source and permission">
      <Field id={id} label="Source">
        <select
          id={id}
          className="field"
          value={value.name}
          required
          onChange={(event) =>
            change({ ...emptySource, name: event.target.value })
          }
        >
          <option value="" disabled>
            Select a source
          </option>
          {value.name && !catalogueSources.includes(value.name) && (
            <option value={value.name}>{value.name}</option>
          )}
          {catalogueSources.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </Field>
      <details className="border-t border-line pt-3">
        <summary className="cursor-pointer font-medium">
          Source details (optional)
        </summary>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {optionalFields.map(([key, label]) => (
            <TextField
              key={key}
              label={label}
              value={value[key]}
              required={false}
              change={(text) => change({ ...value, [key]: text })}
            />
          ))}
        </div>
      </details>
      <label className="flex min-h-8 items-center gap-2 text-sm">
        <input
          type="checkbox"
          className="accent-brand"
          checked={value.reuse_approved}
          onChange={(event) =>
            change({ ...value, reuse_approved: event.target.checked })
          }
        />
        1More has permission to store and publish this data
      </label>
    </EditorSection>
  );
}

function Editor({
  title,
  description,
  onClose,
  submit,
  button = "Save",
  children,
}: {
  title: string;
  description?: string;
  onClose: () => void;
  submit: (signal: AbortSignal) => Promise<unknown>;
  button?: string;
  children: ReactNode;
}) {
  const save = useAdminSave();
  return (
    <Dialog
      title={title}
      description={description}
      onClose={onClose}
      busy={save.busy}
      compact
    >
      <form
        className="flex min-h-0 flex-col"
        onSubmit={(event) => {
          event.preventDefault();
          void save.run(submit, () => {});
        }}
      >
        <div className="trip-dialog-body">
          {save.error && <InlineError message={save.error} />}
          {children}
        </div>
        <div className="dialog-footer">
          <Button variant="secondary" onClick={onClose} disabled={save.busy}>
            Cancel
          </Button>
          <Button type="submit" busy={save.busy}>
            {button}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}

export function CityEditor({
  close,
  saved,
}: {
  close: () => void;
  saved: (id: string) => void;
}) {
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [boundary, setBoundary] = useState("");
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const id = useId();
  let rings: MapPoint[][] = [];
  if (boundary.trim()) {
    try {
      rings = boundaryRings(readCityBoundary(boundary));
    } catch {
      // The editor displays validation errors on save.
    }
  }
  return (
    <Editor
      title="Add city"
      description="Use the approved service-area boundary."
      onClose={close}
      submit={async () => {
        const result = await writeCatalogue<{ id: string }>("/cities", {
          name,
          slug,
          boundary: readCityBoundary(boundary),
          timezone,
        });
        saved(result.id);
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <TextField label="City name" value={name} change={setName} />
        <TextField label="City slug" value={slug} change={setSlug} />
        <TextField label="Time zone" value={timezone} change={setTimezone} />
      </div>
      <Field
        label="City boundary (GeoJSON)"
        id={id}
        hint="Paste a Polygon, MultiPolygon or a GeoJSON export with one polygon feature. Longitude comes first."
      >
        <textarea
          className="field min-h-24"
          id={id}
          value={boundary}
          onChange={(event) => setBoundary(event.target.value)}
          required
        />
      </Field>
      {rings.length > 0 && (
        <AdminMap compact view={boundaryView(rings)} rings={rings} />
      )}
    </Editor>
  );
}

function readCityBoundary(text: string): MapBoundary {
  let input: unknown;
  try {
    input = JSON.parse(text.trim());
  } catch {
    throw new Error("Enter valid GeoJSON.");
  }
  if (
    input &&
    typeof input === "object" &&
    "type" in input &&
    input.type === "FeatureCollection"
  ) {
    if (
      !("features" in input) ||
      !Array.isArray(input.features) ||
      input.features.length !== 1
    ) {
      throw new Error(
        "Use a GeoJSON collection with exactly one city boundary feature.",
      );
    }
    input = input.features[0];
  }
  if (
    input &&
    typeof input === "object" &&
    "type" in input &&
    input.type === "Feature" &&
    "geometry" in input
  ) {
    input = input.geometry;
  }
  if (
    !input ||
    typeof input !== "object" ||
    !("type" in input) ||
    (input.type !== "Polygon" && input.type !== "MultiPolygon") ||
    !("coordinates" in input) ||
    !Array.isArray(input.coordinates)
  ) {
    throw new Error(
      "Use a GeoJSON Polygon or MultiPolygon for the city boundary.",
    );
  }
  return { type: input.type, coordinates: input.coordinates };
}

type PointForm = Omit<Point, "latitude" | "longitude"> & {
  position: MapPoint | null;
  key: number;
};
const defaultPlace: Place = {
  name: "",
  locality: "",
  address: "",
  aliases: [],
  category: "landmark",
  latitude: 0,
  longitude: 0,
  min_zoom: 16,
  priority: 50,
  precision: "UNKNOWN",
  source: emptySource,
  meeting_points: [],
};
export function PlaceEditor({
  cityPath,
  cityName,
  row,
  close,
  saved,
}: {
  cityPath: string;
  cityName?: string;
  row: Draft | null;
  close: () => void;
  saved: () => void;
}) {
  const [data, setData] = useState(() => {
    const { marker_icon_url: _existing, ...fields } = row?.data ?? defaultPlace;
    return fields;
  });
  const markerIcon = useImageUpload(row?.data.marker_icon_url ?? null);
  const [position, setPosition] = useState<MapPoint | null>(
    row
      ? {
          latitude: row.data.latitude,
          longitude: row.data.longitude,
        }
      : null,
  );
  const [alias, setAlias] = useState(data.aliases.join(" | "));
  const [points, setPoints] = useState<PointForm[]>(
    data.meeting_points.map(({ latitude, longitude, ...p }, i) => ({
      ...p,
      key: i,
      position: { latitude, longitude },
    })),
  );
  const [nextKey, setNextKey] = useState(points.length);
  const id = useId();
  const set = <K extends keyof Place>(key: K, value: Place[K]) =>
    setData((previous) => ({ ...previous, [key]: value }));
  const pointSet = (key: number, patch: Partial<PointForm>) =>
    setPoints((previous) =>
      previous.map((p) => (p.key === key ? { ...p, ...patch } : p)),
    );
  return (
    <Editor
      title={row ? "Edit place" : "Add place"}
      description="Save as a draft for review."
      onClose={close}
      submit={async (signal) => {
        if (!position) throw new Error("Pick the place location on the map.");
        if (markerIcon.selecting)
          throw new Error("Wait for the marker icon to open.");
        const payload = {
          ...data,
          ...position,
          marker_icon_upload: await markerIcon.serialize(signal),
          remove_marker_icon: markerIcon.removed || undefined,
          aliases: alias
            .split("|")
            .map((name) => name.trim())
            .filter(Boolean),
          meeting_points: points.map(
            ({ key: _key, position: pin, ...p }, index) => {
              if (!pin)
                throw new Error(
                  `Pick the location for gate ${index + 1} on the map.`,
                );
              return { ...p, ...pin };
            },
          ),
        };
        await writeCatalogue(
          cityPath + "/places" + (row ? `/${row.id}` : ""),
          row ? { version: row.version, place: payload } : payload,
          row ? "PATCH" : "POST",
          { signal, timeoutMs: markerIcon.file ? 90_000 : undefined },
        );
        saved();
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <TextField
          label="Name"
          value={data.name}
          change={(text) => set("name", text)}
        />
        <Field id={id + "-code"} label="Place code">
          <input
            id={id + "-code"}
            className="field"
            value={row?.code ?? ""}
            placeholder="Assigned on save"
            readOnly
          />
        </Field>
        <Field id={id + "-category"} label="Category">
          <select
            id={id + "-category"}
            className="field capitalize"
            value={data.category}
            onChange={(event) => set("category", event.target.value)}
          >
            {categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </select>
        </Field>
        <TextField
          label="Locality"
          value={data.locality}
          change={(text) => set("locality", text)}
          required={false}
        />
        <TextField
          label="Address"
          value={data.address}
          change={(text) => set("address", text)}
          hint="Include the street or area, city, state and PIN code."
        />
        <TextField
          label="Alternate names (separate with |)"
          value={alias}
          change={setAlias}
          required={false}
        />
        <Field id={id + "-precision"} label="Map pin precision">
          <select
            id={id + "-precision"}
            className="field"
            value={data.precision}
            onChange={(event) => set("precision", event.target.value)}
          >
            {["UNKNOWN", "REPRESENTATIVE", "ROOFTOP", "STREET", "LOCALITY"].map(
              (p) => (
                <option key={p} value={p}>
                  {p.charAt(0) + p.slice(1).toLowerCase()}
                </option>
              ),
            )}
          </select>
        </Field>
      </div>
      <MapLocationField
        label="Place location"
        value={position}
        context={[data.name, cityName].filter(Boolean).join(", ")}
        onChange={setPosition}
      />
      <details
        className="border-t border-line pt-3"
        onInvalid={(event) => {
          event.currentTarget.open = true;
        }}
      >
        <summary className="cursor-pointer font-medium">Map display</summary>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {!markerIcon.preview && (
            <TextField
              label="Minimum map zoom"
              type="number"
              min={12}
              max={20}
              step={1}
              value={String(data.min_zoom)}
              change={(text) =>
                set("min_zoom", Number(text || defaultPlace.min_zoom))
              }
            />
          )}
          <TextField
            label="Map priority"
            type="number"
            min={0}
            max={100}
            step={1}
            value={String(data.priority)}
            change={(text) =>
              set("priority", Number(text || defaultPlace.priority))
            }
          />
        </div>
        <div className="mt-3">
          <ImageUpload
            id={id + "-marker-icon"}
            label="Custom marker icon (optional)"
            image={markerIcon}
          />
          <p className="field-hint">
            Photos are cropped to a circle. PNG and transparent artwork stay
            uncropped. Published icons appear in search and on the map.
          </p>
        </div>
      </details>
      <div className="border-t border-line pt-3">
        <SourceFields
          value={data.source}
          change={(source) => set("source", source)}
        />
      </div>
      <div className="border-t border-line pt-3">
        <EditorSection title="Meeting points">
          <div className="grid gap-3">
            {points.map((p, i) => (
              <div
                key={p.key}
                className="grid gap-3 rounded-lg border border-line p-3 sm:grid-cols-2"
              >
                <TextField
                  label={`Gate ${i + 1} name`}
                  value={p.name}
                  change={(name) => pointSet(p.key, { name })}
                />
                <Field id={id + `-use-${p.key}`} label="Use">
                  <select
                    id={id + `-use-${p.key}`}
                    className="field"
                    value={p.use}
                    onChange={(event) =>
                      pointSet(p.key, {
                        use: event.target.value as Point["use"],
                      })
                    }
                  >
                    <option value="BOTH">Pickup and drop-off</option>
                    <option value="PICKUP">Pickup</option>
                    <option value="DROPOFF">Drop-off</option>
                  </select>
                </Field>
                <div className="sm:col-span-2">
                  <MapLocationField
                    label={`Gate ${i + 1} location`}
                    value={p.position}
                    seed={position}
                    context={[data.name, cityName].filter(Boolean).join(", ")}
                    onChange={(pin) => pointSet(p.key, { position: pin })}
                  />
                </div>
                <TextField
                  label="Approach note"
                  value={p.note}
                  change={(note) => pointSet(p.key, { note })}
                  required={false}
                />
                <TextField
                  label="Verification reference"
                  value={p.evidence}
                  change={(evidence) => pointSet(p.key, { evidence })}
                  required={p.verified}
                />
                <label className="flex min-h-8 items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    className="accent-brand"
                    checked={p.verified}
                    onChange={(event) =>
                      pointSet(p.key, { verified: event.target.checked })
                    }
                  />{" "}
                  Field verified
                </label>
                <Button
                  variant="ghost"
                  className="justify-self-start sm:justify-self-end"
                  aria-label={`Remove meeting point ${i + 1}`}
                  onClick={() =>
                    setPoints((current) =>
                      current.filter((point) => point.key !== p.key),
                    )
                  }
                >
                  Remove point
                </Button>
              </div>
            ))}
            <Button
              className="justify-self-start"
              variant="secondary"
              disabled={points.length >= 12}
              onClick={() => {
                setPoints((current) => [
                  ...current,
                  {
                    key: nextKey,
                    name: "",
                    position: null,
                    use: "BOTH",
                    note: "",
                    verified: false,
                    evidence: "",
                  },
                ]);
                setNextKey((key) => key + 1);
              }}
            >
              <Icon name="plus" size={16} />
              Add meeting point
            </Button>
          </div>
        </EditorSection>
      </div>
    </Editor>
  );
}

export function ImportEditor({
  cityPath,
  close,
  preview,
}: {
  cityPath: string;
  close: () => void;
  preview: (batch: BatchPreview) => void;
}) {
  const [source, setSource] = useState(emptySource);
  const [file, setFile] = useState<File | null>(null);
  const id = useId();
  return (
    <Editor
      title="Stage place import"
      description="Review up to 250 rows per CSV before creating drafts."
      onClose={close}
      button="Preview import"
      submit={async (signal) => {
        if (
          !file ||
          !file.name.toLowerCase().endsWith(".csv") ||
          !file.size ||
          file.size > 512000
        )
          throw new Error("Choose a non-empty CSV file up to 500 KB.");
        preview(
          await writeCatalogue<BatchPreview>(
            cityPath + "/imports",
            {
              source,
              rows: readPlacesCsv(await file.text()),
            },
            "POST",
            { signal },
          ),
        );
      }}
    >
      <SourceFields value={source} change={setSource} />
      <FileUpload
        id={id}
        label="Places CSV"
        file={file}
        onSelect={setFile}
        onRemove={() => setFile(null)}
        accept=".csv,text/csv"
        fileLabel="CSV"
        limit="CSV only · Up to 500 KB"
        hint="Leave the code and place ID blank for new places."
        selectedStatus="Ready to preview"
      />
      <div>
        <a
          className="button button-secondary"
          download="places-sample.csv"
          href={
            "data:text/csv;charset=utf-8," + encodeURIComponent(placesSampleCsv)
          }
        >
          Export sample CSV
        </a>
      </div>
    </Editor>
  );
}

export function CatalogueDecision({
  title,
  description,
  close,
  submit,
}: {
  title: string;
  description: string;
  close: () => void;
  submit: (reason: string) => Promise<unknown>;
}) {
  const [reason, setReason] = useState("");
  return (
    <Editor
      title={title}
      description={description}
      onClose={close}
      button="Confirm"
      submit={async () => {
        if (reason.trim().length < 3)
          throw new Error("Enter a short reason for the audit record.");
        return submit(reason.trim());
      }}
    >
      <TextField label="Reason" value={reason} change={setReason} />
    </Editor>
  );
}
