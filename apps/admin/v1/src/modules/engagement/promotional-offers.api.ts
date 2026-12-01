import { apiRequest } from "../../lib/api-client";
import type { ImageUpload } from "../../lib/image-upload";

export const offerDestinations = {
  "my-rides": "My Rides",
  "saved-places": "Saved Places",
  profile: "Profile",
  help: "Help & Support",
  "partner-program": "Partner Program",
  leaderboard: "Leaderboard",
} as const;

export type OfferRoute = keyof typeof offerDestinations;
export type OfferKind = "BANNER" | "COUPON";
export type CouponTerms = {
  code: string;
  role: "RIDER" | "DRIVER" | "BOTH";
  mode: "PERCENT" | "FIXED";
  value: number;
  expiresAt: string;
  limit: number | null;
  accountLimit: number | null;
};
export type OfferLocation = {
  latitude: number;
  longitude: number;
  radiusKm: number;
};
export type OfferFields = {
  kind: OfferKind;
  coupon: CouponTerms | null;
  title: string;
  enabled: boolean;
  audienceType: "ALL" | "SELECTED";
  selectedUserIds: string[];
  blacklistedUserIds: string[];
  isLocationBased: boolean;
  locations: OfferLocation[];
  images: string[];
  route: OfferRoute;
};
export type Offer = OfferFields & { id: string; revision: number };
export const offersPath = "/admin/promotional-offers";

export function saveOffer(
  fields: OfferFields & { image_uploads: ImageUpload[] },
  current: Offer | null,
  signal: AbortSignal,
) {
  return apiRequest<Offer>(
    current ? `${offersPath}/${encodeURIComponent(current.id)}` : offersPath,
    {
      method: current ? "PATCH" : "POST",
      data: current ? { ...fields, revision: current.revision } : fields,
      signal,
      timeoutMs: 90000,
    },
  );
}
