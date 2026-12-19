import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { MapPin } from "lucide-react";
import { CatalogueMarkerIcon } from "./CatalogueMarkerIcon";
import { CataloguePlaceDetails } from "./CataloguePlaceDetails";
import { Dialog } from "./Dialog";
import { Icon } from "./Icon";
import {
  usePublishedMapPlaces,
  type PublishedMapPlaces,
} from "./usePublishedMapPlaces";

export type MapPoint = { latitude: number; longitude: number };
export type MapView = MapPoint & { zoom: number };
export type MapBoundary = {
  type: "Polygon" | "MultiPolygon";
  coordinates: unknown[];
};

const tileSize = 256;
const maxLatitude = 85.05112878;
const tileUrl =
  import.meta.env.VITE_ADMIN_MAP_TILE_URL ||
  "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const overview: MapView = { latitude: 23, longitude: 80, zoom: 4 };

function project(point: MapPoint, zoom: number) {
  const world = tileSize * 2 ** zoom;
  const sine = Math.sin(
    Math.min(maxLatitude, Math.max(-maxLatitude, point.latitude)) *
      (Math.PI / 180),
  );
  return {
    x: ((point.longitude + 180) / 360) * world,
    y: (0.5 - Math.log((1 + sine) / (1 - sine)) / (4 * Math.PI)) * world,
  };
}

function shift(view: MapView, dx: number, dy: number): MapView {
  const world = tileSize * 2 ** view.zoom;
  const position = project(view, view.zoom);
  const y = Math.max(0, Math.min(1, (position.y + dy) / world));
  return {
    zoom: view.zoom,
    longitude: (((((position.x + dx) / world) % 1) + 1) % 1) * 360 - 180,
    latitude: Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * (180 / Math.PI),
  };
}

export function boundaryRings(boundary: MapBoundary): MapPoint[][] {
  const rings =
    boundary.type === "Polygon"
      ? boundary.coordinates.slice(0, 8)
      : boundary.coordinates
          .slice(0, 12)
          .flatMap((polygon) =>
            Array.isArray(polygon) ? polygon.slice(0, 8) : [],
          );
  return rings.flatMap((ring: unknown) => {
    if (!Array.isArray(ring) || ring.length < 4 || ring.length > 2000)
      return [];
    const points: MapPoint[] = [];
    for (const pair of ring) {
      if (
        !Array.isArray(pair) ||
        pair.length !== 2 ||
        typeof pair[0] !== "number" ||
        Math.abs(pair[0]) > 180 ||
        typeof pair[1] !== "number" ||
        Math.abs(pair[1]) > 90
      )
        return [];
      points.push({ longitude: pair[0], latitude: pair[1] });
    }
    return [points];
  });
}

export function boundaryView(rings: MapPoint[][]): MapView {
  if (!rings.length) return overview;
  let left = Infinity,
    top = Infinity,
    right = -Infinity,
    bottom = -Infinity;
  for (const ring of rings) {
    for (const point of ring) {
      const { x, y } = project(point, 0);
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      bottom = Math.max(bottom, y);
    }
  }
  const centre = shift(
    { latitude: 0, longitude: 0, zoom: 0 },
    (left + right) / 2 - tileSize / 2,
    (top + bottom) / 2 - tileSize / 2,
  );
  return {
    ...centre,
    zoom: Math.max(
      1,
      Math.min(
        18,
        Math.floor(
          Math.log2(Math.min(224 / (right - left), 108 / (bottom - top))),
        ),
      ),
    ),
  };
}

export function AdminMap({
  view,
  onMove,
  onPlaceSelect,
  marker,
  centrePin = false,
  rings,
  compact = false,
  framed = true,
}: {
  view: MapView;
  onMove?: (view: MapView) => void;
  onPlaceSelect?: (place: PublishedMapPlaces["features"][number]) => void;
  marker?: MapPoint;
  centrePin?: boolean;
  rings?: MapPoint[][];
  compact?: boolean;
  framed?: boolean;
}) {
  const surface = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const drag = useRef<{
    id: number;
    x: number;
    y: number;
    view: MapView;
  } | null>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const [tileError, setTileError] = useState(false);
  const [visible, setVisible] = useState(false);
  const [selected, setSelected] =
    useState<PublishedMapPlaces["features"][number]>();
  useEffect(() => {
    const node = surface.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => {
      if (entry)
        setSize({
          width: entry.contentRect.width,
          height: entry.contentRect.height,
        });
    });
    observer.observe(node);
    const visibility = new IntersectionObserver(([entry]) => {
      setVisible(Boolean(entry?.isIntersecting));
    });
    visibility.observe(node);
    return () => {
      observer.disconnect();
      visibility.disconnect();
    };
  }, []);
  const position = project(view, view.zoom);
  const originX = position.x - size.width / 2;
  const originY = position.y - size.height / 2;
  const tileCount = 2 ** view.zoom;
  const world = tileCount * tileSize;
  const southwest = shift(view, -size.width / 2, size.height / 2);
  const northeast = shift(view, size.width / 2, -size.height / 2);
  const west = size.width >= world ? -180 : southwest.longitude;
  const east = size.width >= world ? 180 : northeast.longitude;
  const viewport =
    visible &&
    size.width &&
    size.height &&
    west !== east &&
    southwest.latitude < northeast.latitude
      ? `/city-catalogue/viewport?${new URLSearchParams({
          west: west.toFixed(6),
          south: southwest.latitude.toFixed(6),
          east: east.toFixed(6),
          north: northeast.latitude.toFixed(6),
          zoom: String(view.zoom),
        })}`
      : null;
  const catalogue = usePublishedMapPlaces(viewport);
  const labels = new Set<string>();
  const tiles = [];
  if (size.width && size.height) {
    for (
      let y = Math.max(0, Math.floor(originY / tileSize));
      y < Math.min(tileCount, Math.ceil((originY + size.height) / tileSize));
      y++
    ) {
      for (
        let x = Math.floor(originX / tileSize);
        x < Math.ceil((originX + size.width) / tileSize);
        x++
      ) {
        const url = tileUrl
          .replace("{z}", String(view.zoom))
          .replace("{x}", String(((x % tileCount) + tileCount) % tileCount))
          .replace("{y}", String(y));
        tiles.push(
          <img
            key={`${view.zoom}/${x}/${y}`}
            src={url}
            alt=""
            draggable={false}
            loading={compact ? "lazy" : "eager"}
            referrerPolicy="strict-origin-when-cross-origin"
            onLoad={() => setTileError(false)}
            onError={() => setTileError(true)}
            className="pointer-events-none absolute size-64 max-w-none select-none"
            style={{
              left: Math.round(x * tileSize - originX),
              top: Math.round(y * tileSize - originY),
            }}
          />,
        );
      }
    }
  }
  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx || !rings) return;
    ctx.clearRect(0, 0, size.width, size.height);
    const accent =
      surface.current &&
      getComputedStyle(surface.current)
        .getPropertyValue("--color-brand")
        .trim();
    ctx.strokeStyle = accent || "#111";
    ctx.fillStyle = ctx.strokeStyle;
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (const ring of rings) {
      for (const [index, point] of ring.entries()) {
        const pixel = project(point, view.zoom);
        if (index === 0) ctx.moveTo(pixel.x - originX, pixel.y - originY);
        else ctx.lineTo(pixel.x - originX, pixel.y - originY);
      }
      ctx.closePath();
    }
    ctx.globalAlpha = 0.2;
    ctx.fill("evenodd");
    ctx.globalAlpha = 1;
    ctx.stroke();
  }, [rings, size, originX, originY, view.zoom]);
  const markerPosition = marker && project(marker, view.zoom);
  const markerX =
    markerPosition &&
    ((((((markerPosition.x - position.x) / (tileCount * tileSize) + 1.5) % 1) +
      1) %
      1) -
      0.5) *
      tileCount *
      tileSize +
      size.width / 2;
  const zoomBy = (delta: number) =>
    onMove?.({ ...view, zoom: Math.min(19, Math.max(1, view.zoom + delta)) });
  return (
    <div
      className={
        framed
          ? "min-w-0 overflow-hidden rounded-lg border border-line"
          : "min-w-0"
      }
    >
      <div
        className={`relative isolate overflow-hidden bg-canvas ${framed ? "" : "border-t border-line"} ${compact ? (rings ? "h-36" : "h-24") : "h-[clamp(11rem,38dvh,21rem)]"}`}
      >
        <div
          ref={surface}
          role="region"
          aria-label={onMove ? "Interactive map" : "Map preview"}
          tabIndex={onMove ? 0 : undefined}
          className={`absolute inset-0 isolate ${onMove ? "touch-none cursor-grab active:cursor-grabbing focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand" : ""}`}
          onPointerDown={(event) => {
            if (!onMove || !event.isPrimary || event.button !== 0) return;
            if ((event.target as Element).closest("[data-map-place]")) return;
            event.currentTarget.setPointerCapture(event.pointerId);
            drag.current = {
              id: event.pointerId,
              x: event.clientX,
              y: event.clientY,
              view,
            };
          }}
          onPointerMove={(event) => {
            const start = drag.current;
            if (start?.id !== event.pointerId) return;
            const dx = start.x - event.clientX,
              dy = start.y - event.clientY;
            if (dx || dy || view !== start.view)
              onMove?.(shift(start.view, dx, dy));
          }}
          onLostPointerCapture={(event) => {
            if (drag.current?.id === event.pointerId) drag.current = null;
          }}
          onKeyDown={(event) => {
            if (!onMove) return;
            const arrows: Record<string, [number, number]> = {
              ArrowLeft: [-36, 0],
              ArrowRight: [36, 0],
              ArrowUp: [0, -36],
              ArrowDown: [0, 36],
            };
            const delta = arrows[event.key];
            if (!delta) return;
            event.preventDefault();
            onMove(shift(view, ...delta));
          }}
        >
          {tiles}
          {catalogue?.features?.map((feature, index, features) => {
            const [longitude, latitude] = feature.geometry.coordinates;
            const point = project({ longitude, latitude }, view.zoom);
            const x =
                point.x +
                Math.round((position.x - point.x) / world) * world -
                originX,
              y = point.y - originY;
            const key = `${Math.floor(x / 106)}/${Math.floor(y / 30)}`;
            const showLabel = !labels.has(key);
            labels.add(key);
            return (
              <button
                key={feature.id}
                title={feature.properties.name}
                type="button"
                aria-label={feature.properties.name}
                data-map-place=""
                onClick={() =>
                  onPlaceSelect ? onPlaceSelect(feature) : setSelected(feature)
                }
                className="absolute flex -translate-x-1/2 -translate-y-full cursor-pointer flex-col items-center rounded-full focus-visible:z-[301]! focus-visible:outline-brand"
                style={{ left: x, top: y, zIndex: features.length - index }}
              >
                <CatalogueMarkerIcon
                  url={feature.properties.marker_icon_url}
                  category={feature.properties.category}
                  size={28}
                />
                <span className="size-1.5 rounded-full border border-white bg-brand" />
                {showLabel && (
                  <span className="absolute top-full left-1/2 block max-w-28 -translate-x-1/2 truncate rounded bg-white/95 px-1 text-xs text-ink">
                    {feature.properties.name}
                  </span>
                )}
              </button>
            );
          })}
          {rings && (
            <canvas
              ref={canvas}
              aria-hidden="true"
              width={size.width}
              height={size.height}
              className="pointer-events-none absolute inset-0"
            />
          )}
          {(centrePin || markerPosition) && (
            <MapPin
              aria-hidden="true"
              size={compact ? 24 : 30}
              className="pointer-events-none absolute -translate-x-1/2 -translate-y-full fill-brand text-ink drop-shadow-sm"
              style={
                centrePin
                  ? { left: "50%", top: "50%" }
                  : { left: markerX, top: markerPosition!.y - originY }
              }
            />
          )}
        </div>
        {onMove && (
          <div className="absolute right-2 top-2 grid divide-y divide-line rounded-lg border border-line bg-white">
            <button
              type="button"
              className="icon-button hover:bg-canvas disabled:opacity-40"
              aria-label="Zoom in"
              disabled={view.zoom === 19}
              onClick={() => zoomBy(1)}
            >
              <Icon name="plus" size={16} />
            </button>
            <button
              type="button"
              className="icon-button hover:bg-canvas disabled:opacity-40"
              aria-label="Zoom out"
              disabled={view.zoom === 1}
              onClick={() => zoomBy(-1)}
            >
              <Icon name="minus" size={16} />
            </button>
          </div>
        )}
        {tileError && (
          <span className="pointer-events-none absolute left-2 top-2 rounded bg-canvas px-2 py-1 text-xs">
            Some map tiles are unavailable
          </span>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-end gap-x-2 border-t border-line bg-white px-2 py-0.5 text-xs leading-tight text-muted">
        {catalogue?.attributions?.filter(Boolean).map((credit) => (
          <span key={credit}>{credit}</span>
        ))}
        <a
          href="https://www.openstreetmap.org/copyright"
          target="_blank"
          rel="noreferrer"
          className="underline"
        >
          © OpenStreetMap contributors
        </a>
      </div>
      {selected &&
        createPortal(
          <Dialog
            compact
            title="Place details"
            onClose={() => setSelected(undefined)}
          >
            <div className="trip-dialog-body">
              <CataloguePlaceDetails
                place={{
                  ...selected.properties,
                  id: selected.id,
                  longitude: selected.geometry.coordinates[0],
                  latitude: selected.geometry.coordinates[1],
                }}
              />
            </div>
          </Dialog>,
          document.body,
        )}
    </div>
  );
}
