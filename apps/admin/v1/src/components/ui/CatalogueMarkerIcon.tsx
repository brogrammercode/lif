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

const categoryIcons = {
  station: TrainFront,
  hospital: Hospital,
  school: School,
  market: ShoppingBasket,
  shop: Store,
  landmark: Landmark,
  food: Utensils,
};

export function CatalogueMarkerIcon({
  url,
  category,
  className,
}: {
  url?: string | null;
  category?: string;
  className: string;
}) {
  const [failedUrl, setFailedUrl] = useState<string>();
  if (!url || url === failedUrl) {
    const Icon =
      category && Object.hasOwn(categoryIcons, category)
        ? categoryIcons[category as keyof typeof categoryIcons]
        : MapPin;
    return (
      <span
        className={`${className} grid place-items-center rounded-full border border-line bg-white text-ink`}
      >
        <Icon aria-hidden="true" size={14} strokeWidth={1.7} />
      </span>
    );
  }
  return (
    <img
      src={url}
      alt=""
      draggable={false}
      referrerPolicy="no-referrer"
      onError={() => setFailedUrl(url)}
      className={className}
    />
  );
}
