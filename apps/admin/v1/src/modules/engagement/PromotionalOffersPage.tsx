import { useState } from "react";
import { InlineError, StateCard } from "../../components/feedback/StateCard";
import { PageHeading } from "../../components/layout/PageHeading";
import { ActionMenu } from "../../components/ui/ActionMenu";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { CatalogPanel } from "../../components/ui/CatalogPanel";
import { Icon } from "../../components/ui/Icon";
import { Skeleton } from "../../components/ui/Skeleton";
import { ManagementPagination } from "../../components/ui/ManagementControls";
import { useAdminResource, type Paged } from "../../lib/useAdminResource";
import { PromotionalOfferEditor } from "./PromotionalOfferEditor";
import {
  offerDestinations,
  offersPath,
  type Offer,
  type OfferKind,
} from "./promotional-offers.api";

export function PromotionalOffersPage({
  kind = "BANNER",
}: {
  kind?: OfferKind;
}) {
  const isCoupon = kind === "COUPON";
  const name = isCoupon ? "coupon" : "banner";
  const [page, setPage] = useState(1);
  const [editor, setEditor] = useState<Offer | null | undefined>(undefined);
  const path = `${offersPath}?page=${page}&kind=${kind}`;
  const resource = useAdminResource<Paged<Offer>>(path);
  const data = resource.dataPath === path ? resource.data : null;
  const error = resource.errorPath === path ? resource.error : null;
  return (
    <div className="personal-page">
      <PageHeading
        eyebrow="App / User"
        title={isCoupon ? "Coupon" : "Banner"}
        description={
          isCoupon
            ? "Manage ride discounts shown at checkout."
            : "Manage home banners for riders and drivers."
        }
      />
      <CatalogPanel
        title={isCoupon ? "Ride coupons" : "Promotional banners"}
        description={
          isCoupon
            ? "Manage eligibility, redemption limits and expiry."
            : "Manage visibility, images and destinations."
        }
        count={data?.total}
        busy={resource.loading}
        actions={<Button onClick={() => setEditor(null)}>Create {name}</Button>}
      >
        {error && <InlineError message={error} />}
        {error && (
          <Button variant="secondary" onClick={resource.refresh}>
            Retry
          </Button>
        )}
        {!data && !error && (
          <div
            role="status"
            aria-label={`Loading ${name}s`}
            className="grid grid-cols-1 gap-3 px-4 pb-4 sm:grid-cols-2 xl:grid-cols-3"
          >
            {[0, 1, 2].map((index) => (
              <div
                key={index}
                className="overflow-hidden rounded-xl border border-line"
              >
                <Skeleton className="aspect-[2.6/1] w-full rounded-none" />
                <div className="grid gap-3 p-3">
                  <Skeleton className="h-5 w-2/3" />
                  <Skeleton className="h-4 w-1/2" />
                  <Skeleton className="h-4 w-3/4" />
                </div>
              </div>
            ))}
          </div>
        )}
        {data && data.rows.length === 0 && (
          <StateCard
            title={`No ${name}s yet`}
            message={
              isCoupon
                ? "Create a coupon for ride payments."
                : "Create a banner to show on home."
            }
          />
        )}
        {data && data.rows.length > 0 && (
          <>
            <ul
              className="grid grid-cols-1 gap-3 px-4 pb-4 sm:grid-cols-2 xl:grid-cols-3"
              aria-label={isCoupon ? "Coupons" : "Banners"}
            >
              {data.rows.map((offer) => (
                <li
                  key={offer.id}
                  className="min-w-0 overflow-hidden rounded-xl border border-line bg-white"
                >
                  <article aria-label={offer.title}>
                    <div className="relative flex aspect-[2.6/1] items-center justify-center overflow-hidden border-b border-line bg-canvas text-muted">
                      <Icon name="grid" size={20} />
                      {offer.images[0] && (
                        <img
                          key={offer.images[0]}
                          src={offer.images[0]}
                          alt=""
                          loading="lazy"
                          className="absolute inset-0 size-full bg-canvas object-cover"
                          onError={(event) => {
                            event.currentTarget.style.visibility = "hidden";
                          }}
                        />
                      )}
                    </div>
                    <div className="space-y-2 p-3">
                      <div className="flex items-center justify-between gap-2">
                        <h3 className="min-w-0 break-words text-sm font-semibold">
                          {offer.title}
                        </h3>
                        <ActionMenu
                          label={`Actions for ${offer.title}`}
                          items={[
                            {
                              label: `Edit ${name}`,
                              onSelect: () => setEditor(offer),
                            },
                          ]}
                        />
                      </div>
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
                        <Badge
                          active={
                            offer.enabled &&
                            (!offer.coupon ||
                              Date.parse(offer.coupon.expiresAt) > Date.now())
                          }
                        >
                          {!offer.enabled
                            ? "Hidden"
                            : offer.coupon &&
                                Date.parse(offer.coupon.expiresAt) <= Date.now()
                              ? "Expired"
                              : "Live"}
                        </Badge>
                        <span className="text-muted">
                          {offer.coupon
                            ? `${offer.coupon.mode === "PERCENT" ? `${offer.coupon.value}%` : `₹${offer.coupon.value}`} off · ${offer.coupon.role === "BOTH" ? "Riders and drivers" : offer.coupon.role === "RIDER" ? "Riders" : "Drivers"}`
                            : offerDestinations[offer.route]}
                        </span>
                      </div>
                      <p className="field-hint">
                        {offer.audienceType === "ALL"
                          ? "All accounts"
                          : `${offer.selectedUserIds.length} selected`}
                        {" · "}
                        {offer.isLocationBased
                          ? `${offer.locations.length} coverage areas`
                          : "All locations"}
                        {" · "}
                        {offer.images.length}{" "}
                        {offer.images.length === 1 ? "image" : "images"}
                      </p>
                    </div>
                  </article>
                </li>
              ))}
            </ul>
            <ManagementPagination
              data={data}
              disabled={resource.loading}
              onPage={setPage}
            />
          </>
        )}
      </CatalogPanel>
      {editor !== undefined && (
        <PromotionalOfferEditor
          record={editor}
          kind={kind}
          onClose={() => setEditor(undefined)}
          onSaved={() => {
            setEditor(undefined);
            if (page === 1) resource.refresh();
            else setPage(1);
          }}
        />
      )}
    </div>
  );
}
