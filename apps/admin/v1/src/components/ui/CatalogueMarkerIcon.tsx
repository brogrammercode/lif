import { useState } from "react";
import {
  Hospital,
  Landmark,
  MapPin,
  School,
  ShoppingBasket,
  Store,
  TrainFront,
  Utensils,
} from "lucide-react";

const categories = {
  station: { icon: TrainFront, label: "Station" },
  hospital: { icon: Hospital, label: "Hospital" },
  school: { icon: School, label: "School" },
  market: { icon: ShoppingBasket, label: "Market" },
  shop: { icon: Store, label: "Shop" },
  landmark: { icon: Landmark, label: "Landmark" },
  food: { icon: Utensils, label: "Food" },
  other: { icon: MapPin, label: "Place" },
};

function categoryInfo(category?: string) {
  return category && Object.hasOwn(categories, category)
    ? categories[category as keyof typeof categories]
    : categories.other;
}

export function catalogueCategoryLabel(category?: string) {
  return categoryInfo(category).label;
}

export function CatalogueMarkerIcon({
  url,
  category,
  size = 28,
  className = "",
}: {
  url?: string | null;
  category?: string;
  size?: number;
  className?: string;
}) {
  const [failedUrl, setFailedUrl] = useState<string>();
  const { icon: Glyph, label } = categoryInfo(category);
  const badge = Math.round(size * 0.46);
  const frame =
    "size-full rounded-full border-2 border-white bg-canvas shadow-sm";
  return (
    <span
      className={`relative inline-grid shrink-0 ${className}`}
      style={{ width: size, height: size }}
      role="img"
      aria-label={label}
    >
      {url && url !== failedUrl ? (
        <img
          src={url}
          alt=""
          draggable={false}
          referrerPolicy="no-referrer"
          onError={() => setFailedUrl(url)}
          className={`${frame} object-cover`}
        />
      ) : (
        <span className={`${frame} grid place-items-center text-ink`}>
          <Glyph
            aria-hidden="true"
            size={Math.round(size * 0.52)}
            strokeWidth={1.7}
          />
        </span>
      )}
      {category && (
        <span
          aria-hidden="true"
          className="absolute right-0 bottom-0 grid place-items-center rounded-full border border-white bg-ink text-white shadow-sm"
          style={{ width: badge, height: badge }}
        >
          <Glyph size={Math.round(badge * 0.62)} strokeWidth={1.8} />
        </span>
      )}
    </span>
  );
}
