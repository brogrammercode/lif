import { MapLocationViewer } from "../../components/ui/MapLocationField";
import type { LoginLocation as Location } from "./admin-access.type";

export function LoginLocation({
  location,
}: {
  location: Location | null | undefined;
}) {
  if (!location)
    return (
      <div className="login-location">
        <span>Not recorded</span>
        <small className="cell-detail">Available after the next sign-in.</small>
      </div>
    );
  const point =
    location.latitude !== null && location.longitude !== null
      ? { latitude: location.latitude, longitude: location.longitude }
      : null;
  const label = [location.city, location.region, location.country]
    .filter(Boolean)
    .filter((part, index, all) => all.indexOf(part) === index)
    .join(", ");
  const source =
    location.source === "BROWSER"
      ? "Browser permission"
      : location.source === "IP"
        ? "Approximate IP location"
        : "Location unavailable";
  return (
    <div className="login-location">
      <strong className="cell-title">
        {label ||
          (point ? "Recorded location" : null) ||
          "Location unavailable"}
      </strong>
      <small className="cell-detail">
        {source}
        {location.source === "BROWSER" && location.accuracy_m !== null
          ? ` · ±${Math.round(location.accuracy_m)} m`
          : ""}
      </small>
      {location.isp && <small className="cell-detail">{location.isp}</small>}
      {location.ip_address && (
        <small className="cell-detail">
          IP: {location.ip_address}
          {location.ip_origin === "BROWSER_REPORTED"
            ? " (browser-reported)"
            : ""}
        </small>
      )}
      {point && (
        <MapLocationViewer
          point={point}
          zoom={location.source === "IP" ? 11 : 16}
          label={
            location.source === "IP" ? "View approximate area" : "View location"
          }
        />
      )}
    </div>
  );
}
