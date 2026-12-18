import { useEffect, useId, useState } from "react";
import { createPortal } from "react-dom";
import { InlineError } from "../feedback/StateCard";
import { useAdminResource } from "../../lib/useAdminResource";
import { AdminMap, overview, type MapPoint, type MapView } from "./AdminMap";
import { Button } from "./Button";
import { CatalogueMarkerIcon } from "./CatalogueMarkerIcon";
import { Dialog } from "./Dialog";
import { Field } from "./Field";
import { Skeleton } from "./Skeleton";

type SearchResult = {
  lat: string;
  lon: string;
  display_name: string;
  attribution?: string;
  category?: string;
  marker_icon_url?: string | null;
};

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
          <LocationDialog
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

function LocationDialog({
  title,
  initial,
  context,
  close,
  confirm,
}: {
  title: string;
  initial?: MapPoint | null;
  context?: string;
  close: () => void;
  confirm: (point: MapPoint) => void;
}) {
  const id = useId();
  const [view, setView] = useState<MapView>(
    initial ? { ...initial, zoom: 17 } : overview,
  );
  const [canConfirm, setCanConfirm] = useState(Boolean(initial));
  const [query, setQuery] = useState(context?.slice(0, 200) ?? "");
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
  return (
    <Dialog
      compact
      title={title}
      description="Drag the map or use the arrow keys to position the pin."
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
                      className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-[13px] hover:bg-canvas focus-visible:-outline-offset-2"
                      onClick={() => {
                        setView({
                          latitude: Number(result.lat),
                          longitude: Number(result.lon),
                          zoom: 17,
                        });
                        setCanConfirm(true);
                        setTyping(false);
                        setRequest(null);
                      }}
                    >
                      <span className="flex min-w-0 items-center gap-2">
                        {(result.marker_icon_url || result.category) && (
                          <CatalogueMarkerIcon
                            url={result.marker_icon_url}
                            category={result.category}
                            className="size-6 shrink-0 object-contain"
                          />
                        )}
                        <span>{result.display_name}</span>
                      </span>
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
          onMove={(next) => {
            if (
              next.latitude !== view.latitude ||
              next.longitude !== view.longitude
            )
              setCanConfirm(true);
            setView(next);
          }}
        />
        {view.zoom < 12 && (
          <p className="field-hint">Zoom in to confirm the pin.</p>
        )}
      </div>
      <div className="dialog-footer">
        <Button variant="secondary" onClick={close}>
          Cancel
        </Button>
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
