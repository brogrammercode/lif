import { useEffect } from "react";
import { useAdminResource, useDebouncedText } from "../../lib/useAdminResource";

export type PublishedMapPlaces = {
  attributions: string[];
  features: {
    id: string;
    geometry: { coordinates: [number, number] };
    properties: {
      name: string;
      address?: string;
      display_address?: string;
      category?: string;
      marker_icon_url?: string | null;
    };
  }[];
};

export function usePublishedMapPlaces(viewport: string | null) {
  const settled = useDebouncedText(viewport ?? "");
  const path = viewport && settled ? settled : null;
  const resource = useAdminResource<PublishedMapPlaces>(path);
  const { refresh } = resource;
  useEffect(() => {
    if (!path) return;
    const update = () => {
      if (document.visibilityState === "visible") refresh();
    };
    const timer = window.setInterval(update, 30_000);
    document.addEventListener("visibilitychange", update);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", update);
    };
  }, [path, refresh]);
  return viewport ? resource.data : null;
}
