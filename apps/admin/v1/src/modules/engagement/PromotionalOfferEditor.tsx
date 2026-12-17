import { useEffect, useState } from "react";
import { InlineError } from "../../components/feedback/StateCard";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { EditorSection, SettingRow } from "../../components/ui/EditorSection";
import { Field } from "../../components/ui/Field";
import { FileUpload } from "../../components/ui/FileUpload";
import { Icon } from "../../components/ui/Icon";
import type { MapPoint } from "../../components/ui/AdminMap";
import { MapLocationField } from "../../components/ui/MapLocationField";
import { safeMessage } from "../../lib/api-client";
import {
  IMAGE_ACCEPT,
  readImageUpload,
  validateImage,
} from "../../lib/image-upload";
import { useAdminResource, useAdminSave } from "../../lib/useAdminResource";
import { AudiencePicker } from "./AudiencePicker";
import type { UserSummary } from "../users/users.type";
import {
  offerDestinations,
  offersPath,
  type CouponTerms,
  type OfferKind,
  saveOffer,
  type Offer,
  type OfferFields,
  type OfferRoute,
} from "./promotional-offers.api";

function localTime(value?: string) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

const maxImages = 8;
const maxUploadBytes = 3 * 1024 * 1024;
type Area = {
  id: string;
  centre: MapPoint | null;
  radiusKm: string;
};
type Pending = { id: string; file: File };

function FilePreview({ file }: { file: File }) {
  const [src, setSrc] = useState<string>();
  useEffect(() => {
    const url = URL.createObjectURL(file);
    setSrc(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return src && <img src={src} alt="" className="size-full object-contain" />;
}

export function PromotionalOfferEditor({
  record,
  kind,
  onClose,
  onSaved,
}: {
  record: Offer | null;
  kind: OfferKind;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [title, setTitle] = useState(record?.title ?? "");
  const [route, setRoute] = useState<OfferRoute>(record?.route ?? "my-rides");
  const [enabled, setEnabled] = useState(record?.enabled ?? false);
  const [audienceType, setAudience] = useState<OfferFields["audienceType"]>(
    record?.audienceType ?? "ALL",
  );
  const [selected, setSelected] = useState(record?.selectedUserIds ?? []);
  const [blacklisted, setBlacklisted] = useState(
    record?.blacklistedUserIds ?? [],
  );
  const known = useAdminResource<UserSummary[]>(
    record &&
      (record.selectedUserIds.length || record.blacklistedUserIds.length)
      ? `${offersPath}/${encodeURIComponent(record.id)}/accounts`
      : null,
  );
  const isCoupon = kind === "COUPON";
  const name = isCoupon ? "coupon" : "banner";
  const [coupon, setCoupon] = useState({
    code: record?.coupon?.code ?? "",
    role: record?.coupon?.role ?? "BOTH",
    mode: record?.coupon?.mode ?? "PERCENT",
    value: record?.coupon?.value.toString() ?? "",
    expiresAt: localTime(record?.coupon?.expiresAt),
    limit: record?.coupon?.limit?.toString() ?? "",
    accountLimit: record?.coupon?.accountLimit?.toString() ?? "",
  });
  const [isLocationBased, setLocationBased] = useState(
    record?.isLocationBased ?? false,
  );
  const [images, setImages] = useState(record?.images ?? []);
  const [pending, setPending] = useState<Pending[]>([]);
  const [imageError, setImageError] = useState<string>();
  const [areas, setAreas] = useState<Area[]>(() =>
    (record?.locations ?? []).map((area) => ({
      id: crypto.randomUUID(),
      centre: { latitude: area.latitude, longitude: area.longitude },
      radiusKm: String(area.radiusKm),
    })),
  );
  const save = useAdminSave();
  const imageCount = images.length + pending.length;

  function choose(files: File[]) {
    try {
      files.forEach(validateImage);
      const combined = [...pending.map((image) => image.file), ...files];
      if (combined.length + images.length > maxImages)
        throw new Error("Choose up to eight banner images.");
      if (
        combined.reduce((bytes, file) => bytes + file.size, 0) > maxUploadBytes
      )
        throw new Error("Use up to 3 MB of new images per save.");
      setPending((previous) => [
        ...previous,
        ...files.map((file) => ({ id: crypto.randomUUID(), file })),
      ]);
      setImageError(undefined);
    } catch (error) {
      setImageError(safeMessage(error));
    }
  }

  return (
    <Dialog
      compact
      title={`${record ? "Edit" : "Create"} ${name}`}
      onClose={onClose}
      busy={save.busy}
    >
      <form
        className="flex min-h-0 flex-col"
        onSubmit={(event) => {
          event.preventDefault();
          save.clearError();
          if (enabled && !imageCount) {
            setImageError("Add an image before enabling this campaign.");
            return;
          }
          setImageError(undefined);
          void save.run(async (signal) => {
            if (isLocationBased && !areas.length)
              throw new Error("Add at least one coverage area.");
            const locations = isLocationBased
              ? areas.map(({ centre, radiusKm }, index) => {
                  if (!centre)
                    throw new Error(
                      `Pick the centre of coverage area ${index + 1} on the map.`,
                    );
                  return { ...centre, radiusKm: Number(radiusKm) };
                })
              : (record?.locations ?? []);
            return saveOffer(
              {
                title,
                kind,
                coupon: isCoupon
                  ? {
                      code: coupon.code.trim().toUpperCase(),
                      role: coupon.role,
                      mode: coupon.mode,
                      value: Number(coupon.value),
                      expiresAt:
                        record?.coupon &&
                        coupon.expiresAt === localTime(record.coupon.expiresAt)
                          ? record.coupon.expiresAt
                          : new Date(coupon.expiresAt).toISOString(),
                      limit: coupon.limit ? Number(coupon.limit) : null,
                      accountLimit: coupon.accountLimit
                        ? Number(coupon.accountLimit)
                        : null,
                    }
                  : null,
                route,
                enabled,
                audienceType,
                selectedUserIds: selected,
                blacklistedUserIds: blacklisted,
                isLocationBased,
                locations,
                images,
                image_uploads: await Promise.all(
                  pending.map(({ file }) => readImageUpload(file, signal)),
                ),
              },
              record,
              signal,
            );
          }, onSaved);
        }}
      >
        <div className="trip-dialog-body">
          <fieldset className="grid min-w-0 gap-3" disabled={save.busy}>
            <div>
              <EditorSection
                title={isCoupon ? "Coupon details" : "Banner details"}
              >
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field id="offer-title" label="Title">
                    <input
                      className="field"
                      id="offer-title"
                      required
                      maxLength={100}
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                    />
                  </Field>
                  {!isCoupon && (
                    <Field id="offer-route" label="Destination">
                      <select
                        className="field"
                        id="offer-route"
                        value={route}
                        onChange={(event) =>
                          setRoute(event.target.value as OfferRoute)
                        }
                      >
                        {Object.entries(offerDestinations).map(
                          ([key, value]) => (
                            <option key={key} value={key}>
                              {value}
                            </option>
                          ),
                        )}
                      </select>
                    </Field>
                  )}
                </div>
                <SettingRow
                  label={isCoupon ? "Show at checkout" : "Show on home"}
                  checked={enabled}
                  onChange={setEnabled}
                  disabled={save.busy}
                />
              </EditorSection>
            </div>
            {isCoupon && (
              <div className="border-t border-line pt-3">
                <EditorSection title="Coupon terms">
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Field id="coupon-code" label="Coupon code">
                      <input
                        id="coupon-code"
                        className="field uppercase"
                        required
                        minLength={3}
                        maxLength={32}
                        pattern="[A-Za-z0-9][A-Za-z0-9_-]{2,31}"
                        placeholder="RIDE25"
                        value={coupon.code}
                        onChange={(event) =>
                          setCoupon({
                            ...coupon,
                            code: event.target.value.toUpperCase(),
                          })
                        }
                      />
                    </Field>
                    <Field id="coupon-role" label="Available to">
                      <select
                        id="coupon-role"
                        className="field"
                        value={coupon.role}
                        onChange={(event) =>
                          setCoupon({
                            ...coupon,
                            role: event.target.value as CouponTerms["role"],
                          })
                        }
                      >
                        <option value="BOTH">Riders and drivers</option>
                        <option value="RIDER">Riders</option>
                        <option value="DRIVER">Drivers</option>
                      </select>
                    </Field>
                    <Field id="coupon-mode" label="Discount type">
                      <select
                        id="coupon-mode"
                        className="field"
                        value={coupon.mode}
                        onChange={(event) =>
                          setCoupon({
                            ...coupon,
                            mode: event.target.value as CouponTerms["mode"],
                          })
                        }
                      >
                        <option value="PERCENT">Percentage</option>
                        <option value="FIXED">Fixed value</option>
                      </select>
                    </Field>
                    <Field
                      id="coupon-value"
                      label={
                        coupon.mode === "PERCENT"
                          ? "Discount (%)"
                          : "Discount (₹)"
                      }
                    >
                      <input
                        id="coupon-value"
                        className="field"
                        type="number"
                        min="0.01"
                        max={coupon.mode === "PERCENT" ? 100 : 9999999999.99}
                        step="0.01"
                        required
                        value={coupon.value}
                        onChange={(event) =>
                          setCoupon({ ...coupon, value: event.target.value })
                        }
                      />
                    </Field>
                    <Field id="coupon-expiry" label="Expiry (local time)">
                      <input
                        id="coupon-expiry"
                        className="field"
                        type="datetime-local"
                        required
                        value={coupon.expiresAt}
                        onChange={(event) =>
                          setCoupon({
                            ...coupon,
                            expiresAt: event.target.value,
                          })
                        }
                      />
                    </Field>
                    {(
                      [
                        ["limit", "Total redemptions"],
                        ["accountLimit", "Redemptions per account"],
                      ] as const
                    ).map(([key, label]) => (
                      <Field key={key} id={`coupon-${key}`} label={label}>
                        <input
                          id={`coupon-${key}`}
                          className="field"
                          type="number"
                          min="1"
                          max="1000000"
                          step="1"
                          placeholder="Unlimited"
                          value={coupon[key]}
                          onChange={(event) =>
                            setCoupon({ ...coupon, [key]: event.target.value })
                          }
                        />
                      </Field>
                    ))}
                  </div>
                </EditorSection>
              </div>
            )}
            <div className="border-t border-line pt-3">
              <div className="space-y-3">
                <FileUpload
                  id="banner-files"
                  label={isCoupon ? "Coupon images" : "Banner images"}
                  compact
                  accept={IMAGE_ACCEPT}
                  fileLabel="images"
                  limit="JPEG, PNG or WebP · Up to 3 MB per save"
                  hint={`Upload on save · ${imageCount} of ${maxImages} images`}
                  disabled={save.busy || imageCount >= maxImages}
                  onSelectFiles={choose}
                />
                {imageCount > 0 && (
                  <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {images.map((url, index) => (
                      <li
                        key={url}
                        className="overflow-hidden rounded-lg border border-line"
                      >
                        <div className="aspect-[2/1] bg-canvas">
                          <img
                            src={url}
                            alt=""
                            className="size-full object-contain"
                          />
                        </div>
                        <Button
                          variant="ghost"
                          className="w-full"
                          aria-label={`Remove saved image ${index + 1}`}
                          onClick={() =>
                            setImages((previous) =>
                              previous.filter((image) => image !== url),
                            )
                          }
                        >
                          <Icon name="close" size={14} /> Remove
                        </Button>
                      </li>
                    ))}
                    {pending.map(({ file, id }) => (
                      <li
                        key={id}
                        className="overflow-hidden rounded-lg border border-line"
                      >
                        <div className="aspect-[2/1] bg-canvas">
                          <FilePreview file={file} />
                        </div>
                        <Button
                          variant="ghost"
                          className="w-full"
                          aria-label={`Remove ${file.name}`}
                          onClick={() => {
                            setPending((previous) =>
                              previous.filter((image) => image.id !== id),
                            );
                            setImageError(undefined);
                          }}
                        >
                          <Icon name="close" size={14} /> Remove
                        </Button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
            <div className="border-t border-line pt-3">
              <EditorSection title="Audience">
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field
                    id="offer-audience"
                    label={`Who can see this ${name}?`}
                  >
                    <select
                      className="field"
                      id="offer-audience"
                      value={audienceType}
                      onChange={(event) =>
                        setAudience(
                          event.target.value === "SELECTED"
                            ? "SELECTED"
                            : "ALL",
                        )
                      }
                    >
                      <option value="ALL">All accounts</option>
                      <option value="SELECTED">Selected accounts</option>
                    </select>
                  </Field>
                </div>
                {audienceType === "SELECTED" && (
                  <AudiencePicker
                    id="offer-selected"
                    label="Selected accounts"
                    ids={selected}
                    known={known.data ?? []}
                    onChange={setSelected}
                    disabled={save.busy}
                  />
                )}
                <AudiencePicker
                  id="offer-blacklist"
                  label="Excluded accounts"
                  ids={blacklisted}
                  known={known.data ?? []}
                  onChange={setBlacklisted}
                  disabled={save.busy}
                />
                {known.error && (
                  <Button variant="secondary" onClick={known.refresh}>
                    Retry account details
                  </Button>
                )}
              </EditorSection>
            </div>
            <div className="border-t border-line pt-3">
              <EditorSection title="Coverage">
                <SettingRow
                  label="Limit to coverage areas"
                  checked={isLocationBased}
                  onChange={setLocationBased}
                  disabled={save.busy}
                />
                {isLocationBased && (
                  <div className="space-y-3">
                    {areas.map((area, index) => (
                      <div key={area.id} className="grid gap-2">
                        <MapLocationField
                          label={`Coverage area ${index + 1} centre`}
                          value={area.centre}
                          onChange={(centre) =>
                            setAreas((previous) =>
                              previous.map((row) =>
                                row.id === area.id ? { ...row, centre } : row,
                              ),
                            )
                          }
                        />
                        <div className="flex items-end gap-2">
                          <Field
                            className="min-w-0 flex-1"
                            id={`offer-radius-${area.id}`}
                            label="Radius (km)"
                          >
                            <input
                              id={`offer-radius-${area.id}`}
                              className="field"
                              type="number"
                              required
                              min={0.001}
                              max={500}
                              step="any"
                              value={area.radiusKm}
                              onChange={(event) =>
                                setAreas((previous) =>
                                  previous.map((row) =>
                                    row.id === area.id
                                      ? { ...row, radiusKm: event.target.value }
                                      : row,
                                  ),
                                )
                              }
                            />
                          </Field>
                          <Button
                            variant="secondary"
                            aria-label={`Remove area ${index + 1}`}
                            onClick={() =>
                              setAreas((previous) =>
                                previous.filter((row) => row.id !== area.id),
                              )
                            }
                          >
                            Remove
                          </Button>
                        </div>
                      </div>
                    ))}
                    <Button
                      variant="secondary"
                      disabled={areas.length >= 20}
                      onClick={() =>
                        setAreas((previous) => [
                          ...previous,
                          {
                            id: crypto.randomUUID(),
                            centre: null,
                            radiusKm: "",
                          },
                        ])
                      }
                    >
                      Add area
                    </Button>
                  </div>
                )}
              </EditorSection>
            </div>
          </fieldset>
        </div>
        {(imageError || save.error) && (
          <div className="shrink-0 px-5 pb-3">
            <InlineError message={imageError ?? save.error ?? ""} />
          </div>
        )}
        <div className="dialog-footer">
          <Button variant="secondary" disabled={save.busy} onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" busy={save.busy}>
            {record ? "Save changes" : `Create ${name}`}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
