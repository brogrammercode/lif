import { useEffect, useId, useState } from "react";
import { createPortal } from "react-dom";
import { LocateFixed } from "lucide-react";
import { InlineError } from "../feedback/StateCard";
import { useAdminResource, useDebouncedText } from "../../lib/useAdminResource";
import { AdminMap, overview, type MapPoint, type MapView } from "./AdminMap";
import { Button } from "./Button";
import { CatalogueMarkerIcon } from "./CatalogueMarkerIcon";
import { CataloguePlaceDetails } from "./CataloguePlaceDetails";
import { Dialog } from "./Dialog";
import { DigipinValue } from "./DigipinValue";
import { Field } from "./Field";
import { Skeleton } from "./Skeleton";
import { EntityIdentityCopy } from "./VehicleIdentity";

type SearchResult = {
  lat: string;
  catalogue_place_id?: string;
  lon: string;
  display_name: string;
  name?: string;
  address?: string | object;
  display_address?: string;
  attribution?: string;
  category?: string;
  marker_icon_url?: string | null;
  address_level?: "locality" | "coordinates" | "digipin";
  digipin?: string;
};

function locationCopy(result: SearchResult) {
  if (result.address_level === "digipin")
    return { title: "Pinned location", detail: "" };
  if (result.address_level === "coordinates")
    return { title: "Pinned location", detail: "" };
  const [label, ...parts] = (result.display_name ?? "").split(",");
  const detail =
    result.display_address?.trim() ||
    (typeof result.address === "string" && result.address.trim()
      ? result.address
      : parts
          .map((part) => part.trim())
          .filter(Boolean)
          .join(", "));
  return {
    title: result.name?.trim() || label?.trim() || "Selected location",
    detail:
      result.address_level === "locality"
        ? ["Approximate area", detail, result.attribution]
            .filter(Boolean)
            .join(" · ")
        : detail,
  };
}

export function MapLocationField({
  label,
  value,
  seed,
  context,
  onChange,
}: {
  label: string;
  value: MapPoint | null;
  seed?: MapPoint | null;
  context?: string;
  onChange: (location: MapPoint) => void;
}) {
  const [open, setOpen] = useState(false);
  const start = value ?? seed;
  return (
    <div className="min-w-0 rounded-lg border border-line">
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 px-3 py-2">
        <div className="min-w-0">
          <p className="text-xs font-semibold">{label}</p>
          {!value && <p className="field-hint">No location selected</p>}
        </div>
        <Button
          variant="secondary"
          className="map-field-action"
          aria-label={`Pick from map · ${label}`}
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
        >
          Pick from map
        </Button>
      </div>
      <AdminMap
        compact
        framed={false}
        view={start ? { ...start, zoom: 16 } : overview}
        marker={value ?? undefined}
      />
      {open &&
        createPortal(
          <MapLocationDialog
            title={label}
            initial={start}
            context={context}
            close={() => setOpen(false)}
            confirm={(point) => {
              onChange(point);
              setOpen(false);
            }}
          />,
          document.body,
        )}
    </div>
  );
}

export function MapLocationDialog({
  title,
  initial,
  initialZoom = 17,
  context,
  close,
  confirm,
}: {
  title: string;
  initial?: MapPoint | null;
  initialZoom?: number;
  context?: string;
  close: () => void;
  confirm?: (point: MapPoint) => void;
}) {
  const id = useId();
  const [view, setView] = useState<MapView>(
    initial ? { ...initial, zoom: initialZoom } : overview,
  );
  const [canConfirm, setCanConfirm] = useState(Boolean(initial));
  const [query, setQuery] = useState(context?.slice(0, 200) ?? "");
  const [selection, setSelection] = useState<SearchResult | null>(null);
  const [typing, setTyping] = useState(false);
  const [request, setRequest] = useState<{
    term: string;
    suggest: boolean;
  } | null>(null);
  const term = query.trim();
  useEffect(() => {
    if (!typing || term.length < 3) return;
    const timer = window.setTimeout(
      () => setRequest({ term, suggest: true }),
      1000,
    );
    return () => window.clearTimeout(timer);
  }, [typing, query, term]);
  const path =
    request?.term === term
      ? `/geocode/search?${new URLSearchParams({ q: term, limit: "5", suggest: String(request.suggest) })}`
      : null;
  const search = useAdminResource<SearchResult[]>(path);
  const coordinates = new URLSearchParams({
    latitude: String(view.latitude),
    longitude: String(view.longitude),
    pin: "true",
  }).toString();
  const codeSelection = selection?.address_level === "digipin";
  const requestedPin =
    canConfirm && (!selection || codeSelection) ? coordinates : "";
  const settledPin = useDebouncedText(requestedPin);
  const reversePath =
    requestedPin && requestedPin === settledPin
      ? `/geocode/reverse?${settledPin}`
      : null;
  const reverse = useAdminResource<SearchResult>(reversePath);
  const resolved =
    reversePath && reverse.dataPath === reversePath ? reverse.data : null;
  const location = codeSelection
    ? (resolved ?? selection)
    : (selection ?? resolved);
  const currentCode = location?.digipin ?? selection?.digipin;
  function choose(result: SearchResult) {
    const latitude = Number(result.lat),
      longitude = Number(result.lon);
    if (
      !Number.isFinite(latitude) ||
      !Number.isFinite(longitude) ||
      Math.abs(latitude) > 90 ||
      Math.abs(longitude) > 180
    )
      return;
    setSelection(result);
    setView({ latitude, longitude, zoom: Math.max(view.zoom, 17) });
    setCanConfirm(true);
    setQuery(
      result.address_level === "digipin" && result.digipin
        ? result.digipin
        : locationCopy(result).title,
    );
    setTyping(false);
    setRequest(null);
  }
  return (
    <Dialog
      compact
      title={title}
      description={
        confirm
          ? "Drag the map or use the arrow keys to position the pin."
          : "Search, select a marker or drag to explore published places."
      }
      onClose={close}
    >
      <div className="trip-dialog-body">
        <form
          className="flex items-end gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            event.stopPropagation();
            if (term.length < 3) return;
            if (request?.term === term && !request.suggest) search.refresh();
            setTyping(false);
            setRequest({ term, suggest: false });
          }}
        >
          <Field className="min-w-0 flex-1" id={id} label="Search for a place">
            <input
              id={id}
              type="search"
              className="field"
              placeholder="Place or address"
              value={query}
              minLength={3}
              maxLength={200}
              onChange={(event) => {
                setQuery(event.target.value);
                setRequest(null);
                setTyping(true);
              }}
            />
          </Field>
        </form>
        {path && (
          <div aria-live="polite">
            {search.error && search.errorPath === path ? (
              <InlineError message={search.error} />
            ) : search.loading || search.dataPath !== path ? (
              <div className="rounded-lg border border-line px-3 py-2">
                <span className="sr-only">Searching…</span>
                <Skeleton className="h-3 w-2/3" />
              </div>
            ) : search.data?.length ? (
              <ul className="max-h-36 divide-y divide-line overflow-y-auto rounded-lg border border-line">
                {search.data.map((result, index) => (
                  <li key={index}>
                    <button
                      type="button"
                      aria-label={
                        result.attribution === "GeoNames"
                          ? `${result.display_name} GeoNames`
                          : result.display_name
                      }
                      className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-[13px] hover:bg-canvas focus-visible:-outline-offset-2"
                      onClick={() => choose(result)}
                    >
                      <div className="vehicle-identity">
                        <CatalogueMarkerIcon
                          url={result.marker_icon_url}
                          category={result.category}
                          size={28}
                        />
                        {result.address_level === "digipin" &&
                        result.digipin ? (
                          <DigipinValue code={result.digipin} />
                        ) : (
                          <EntityIdentityCopy {...locationCopy(result)} />
                        )}
                      </div>
                      {result.attribution === "GeoNames" && (
                        <span className="shrink-0 text-xs text-muted">
                          GeoNames
                        </span>
                      )}
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="field-hint">
                No matching places. Press Enter to search for an address or move
                the map to pick a point.
              </p>
            )}
          </div>
        )}
        <AdminMap
          view={view}
          centrePin
          onPlaceSelect={({ geometry, properties, id: placeId }) => {
            const [longitude, latitude] = geometry.coordinates;
            choose({
              ...properties,
              catalogue_place_id: placeId,
              lat: String(latitude),
              lon: String(longitude),
              display_name:
                properties.display_address ??
                [properties.name, properties.address]
                  .filter(Boolean)
                  .join(", "),
            });
          }}
          onMove={(next) => {
            if (
              next.latitude !== view.latitude ||
              next.longitude !== view.longitude
            ) {
              setCanConfirm(true);
              setSelection(null);
            }
            setView(next);
          }}
        />
        {selection?.catalogue_place_id ? (
          <CataloguePlaceDetails
            key={selection.catalogue_place_id}
            place={{
              id: selection.catalogue_place_id,
              name: locationCopy(selection).title,
              category: selection.category,
              marker_icon_url: selection.marker_icon_url,
              display_address: locationCopy(selection).detail,
              longitude: Number(selection.lon),
              latitude: Number(selection.lat),
            }}
          />
        ) : (
          canConfirm && (
            <div
              aria-live="polite"
              className="grid gap-2 rounded-lg border border-line px-3 py-2.5"
            >
              <div className="vehicle-identity">
                <CatalogueMarkerIcon
                  url={location?.marker_icon_url}
                  category={location?.category}
                  size={30}
                />
                <EntityIdentityCopy
                  title={
                    location ? locationCopy(location).title : "Pinned location"
                  }
                  detail={
                    location
                      ? locationCopy(location).detail
                      : requestedPin &&
                          (!reversePath ||
                            reverse.loading ||
                            (reverse.dataPath !== reversePath &&
                              reverse.errorPath !== reversePath))
                        ? "Finding the address…"
                        : undefined
                  }
                />
              </div>
              <p className="flex items-center gap-1.5 text-xs text-muted">
                <LocateFixed size={14} aria-hidden="true" />
                <span className="tabular-nums">
                  {view.latitude.toFixed(6)}, {view.longitude.toFixed(6)}
                </span>
              </p>
              {currentCode && (
                <DigipinValue key={currentCode} code={currentCode} copyable />
              )}
            </div>
          )
        )}
        {confirm && view.zoom < 12 && (
          <p className="field-hint">Zoom in to confirm the pin.</p>
        )}
      </div>
      <div className="dialog-footer">
        <Button variant="secondary" onClick={close}>
          {confirm ? "Cancel" : "Close"}
        </Button>
        {confirm && (
          <Button
            disabled={!canConfirm || view.zoom < 12}
            onClick={() =>
              confirm({
                latitude: view.latitude,
                longitude: view.longitude,
              })
            }
          >
            Confirm location
          </Button>
        )}
      </div>
    </Dialog>
  );
}

export function MapLocationViewer({
  point,
  label,
  zoom = 16,
}: {
  point: MapPoint;
  label: string;
  zoom?: number;
}) {
  const [open, setOpen] = useState(false);
  const [view, setView] = useState<MapView>({ ...point, zoom });
  return (
    <>
      <Button
        variant="ghost"
        className="map-field-action self-start"
        aria-haspopup="dialog"
        onClick={() => {
          setView({ ...point, zoom });
          setOpen(true);
        }}
      >
        {label}
      </Button>
      {open &&
        createPortal(
          <Dialog compact title={label} onClose={() => setOpen(false)}>
            <div className="trip-dialog-body">
              <AdminMap view={view} onMove={setView} marker={point} />
            </div>
          </Dialog>,
          document.body,
        )}
    </>
  );
}
