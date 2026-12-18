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
  avatar = false,
}: {
  url?: string | null;
  category?: string;
  className: string;
  framePhoto?: boolean;
  avatar?: boolean;
}) {
  const [failedUrl, setFailedUrl] = useState<string>();
  const [photoUrl, setPhotoUrl] = useState<string>();
  useEffect(() => {
    if (avatar || !framePhoto || !url) return;
    let current = true;
    void isFullBleedPhoto(url).then((photo) => {
      if (current) setPhotoUrl(photo ? url : undefined);
    });
    return () => {
      current = false;
    };
  }, [avatar, framePhoto, url]);
  const framed = avatar || (framePhoto && url === photoUrl);
  const frame = "rounded-full border-2 border-white bg-white shadow-sm";
  if (!url || url === failedUrl) {
    const Icon =
      category && Object.hasOwn(categoryIcons, category)
        ? categoryIcons[category as keyof typeof categoryIcons]
        : MapPin;
    return (
      <span
        className={`${className} grid place-items-center text-ink ${avatar ? frame : "rounded-full border border-line bg-white"}`}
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
      className={`${className}${framed ? ` ${frame} object-cover!` : ""}`}
    />
  );
}
