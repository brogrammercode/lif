import { LocateFixed } from "lucide-react";
import { InlineError } from "../feedback/StateCard";
import { useAdminResource } from "../../lib/useAdminResource";
import { Badge } from "./Badge";
import { Button } from "./Button";
import { DigipinValue } from "./DigipinValue";
import {
  CatalogueMarkerIcon,
  catalogueCategoryLabel,
} from "./CatalogueMarkerIcon";
import { Skeleton } from "./Skeleton";
import { EntityIdentityCopy } from "./VehicleIdentity";

export type CataloguePlaceSummary = {
  id: string;
  name: string;
  category?: string;
  address?: string;
  display_address?: string;
  marker_icon_url?: string | null;
  latitude: number;
  longitude: number;
};

type PublishedPlace = CataloguePlaceSummary & {
  attribution?: string;
  digipin?: string | null;
  meeting_points?: {
    id: string;
    name: string;
    note?: string;
    use: "PICKUP" | "DROPOFF" | "BOTH";
  }[];
};

const direction = {
  PICKUP: "Pickup",
  DROPOFF: "Drop-off",
  BOTH: "Pickup and drop-off",
};

export function CataloguePlaceDetails({
  place,
}: {
  place: CataloguePlaceSummary;
}) {
  const path = `/city-catalogue/places/${encodeURIComponent(place.id)}`;
  const resource = useAdminResource<PublishedPlace>(path);
  const full = resource.dataPath === path ? resource.data : null;
  const detail = { ...place, ...full };
  const failed = resource.errorPath === path && resource.error;
  return (
    <section
      aria-label="Place details"
      className="grid gap-3 rounded-lg border border-line px-3 py-2.5"
    >
      <div className="vehicle-identity">
        <CatalogueMarkerIcon
          url={detail.marker_icon_url}
          category={detail.category}
          size={42}
        />
        <EntityIdentityCopy
          title={detail.name}
          detail={detail.display_address ?? detail.address}
        >
          {detail.category && (
            <Badge tone="inactive">
              {catalogueCategoryLabel(detail.category)}
            </Badge>
          )}
        </EntityIdentityCopy>
      </div>
      <p className="flex items-center gap-1.5 text-xs text-muted">
        <LocateFixed size={14} aria-hidden="true" />
        <span className="tabular-nums">
          {detail.latitude.toFixed(6)}, {detail.longitude.toFixed(6)}
        </span>
      </p>
      {full?.digipin && (
        <DigipinValue key={full.digipin} code={full.digipin} copyable />
      )}
      {failed ? (
        <div className="grid justify-items-start gap-2">
          <InlineError message={failed} />
          <Button variant="secondary" onClick={resource.refresh}>
            Retry
          </Button>
        </div>
      ) : resource.loading ? (
        <div aria-label="Loading place details" role="status">
          <Skeleton className="h-3 w-1/2" />
        </div>
      ) : null}
      {Boolean(full?.meeting_points?.length) && (
        <ul
          aria-label="Verified meeting points"
          className="divide-y divide-line border-t border-line"
        >
          {full?.meeting_points?.map((point) => (
            <li
              key={point.id}
              className="flex flex-wrap justify-between gap-2 pt-2"
            >
              <EntityIdentityCopy title={point.name} detail={point.note} />
              <Badge tone="inactive">{direction[point.use]}</Badge>
            </li>
          ))}
        </ul>
      )}
      {full?.attribution && (
        <p className="text-xs text-muted">{full.attribution}</p>
      )}
    </section>
  );
}
