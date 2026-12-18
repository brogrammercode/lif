import { useEffect, useState } from "react";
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

const photoChecks = new Map<string, Promise<boolean>>();

function isFullBleedPhoto(url: string) {
  const cached = photoChecks.get(url);
  if (cached) return cached;
  const check = new Promise<boolean>((resolve) => {
    const image = new Image();
    image.crossOrigin = "anonymous";
    image.onerror = () => resolve(false);
    image.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 4;
      const context = canvas.getContext("2d");
      if (!context) return resolve(false);
      try {
        context.drawImage(image, 0, 0, 4, 4);
        const { data } = context.getImageData(0, 0, 4, 4);
        resolve([3, 15, 51, 63].every((index) => (data[index] ?? 0) >= 250));
      } catch {
        resolve(false);
      }
    };
    image.src = url;
  });
  if (photoChecks.size >= 150) {
    const first = photoChecks.keys().next().value;
    if (first) photoChecks.delete(first);
  }
  photoChecks.set(url, check);
  return check;
}

export function CatalogueMarkerIcon({
  url,
  category,
  className,
  framePhoto = false,
}: {
  url?: string | null;
  category?: string;
  className: string;
  framePhoto?: boolean;
}) {
  const [failedUrl, setFailedUrl] = useState<string>();
  const [photoUrl, setPhotoUrl] = useState<string>();
  useEffect(() => {
    if (!framePhoto || !url) return;
    let current = true;
    void isFullBleedPhoto(url).then((photo) => {
      if (current) setPhotoUrl(photo ? url : undefined);
    });
    return () => {
      current = false;
    };
  }, [framePhoto, url]);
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
      className={`${className}${framePhoto && url === photoUrl ? " rounded-full border-2 border-white object-cover! shadow-sm" : ""}`}
    />
  );
}
