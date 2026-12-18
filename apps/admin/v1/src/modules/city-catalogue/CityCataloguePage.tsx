import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Map as MapIcon } from "lucide-react";
import { InlineError } from "../../components/feedback/StateCard";
import { PageHeading } from "../../components/layout/PageHeading";
import { ActionMenu } from "../../components/ui/ActionMenu";
import {
  boundaryView,
  overview,
  type MapView,
} from "../../components/ui/AdminMap";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { CatalogueMarkerIcon } from "../../components/ui/CatalogueMarkerIcon";
import { CatalogPanel, TableLoading } from "../../components/ui/CatalogPanel";
import { Icon } from "../../components/ui/Icon";
import { MapLocationDialog } from "../../components/ui/MapLocationField";
import { EntityIdentityCopy } from "../../components/ui/VehicleIdentity";
import { FilterSelect } from "../../components/ui/ManagementControls";
import { apiRequest } from "../../lib/api-client";
import { useAdminResource, useAdminSave } from "../../lib/useAdminResource";
import {
  CatalogueDecision,
  CityEditor,
  ImportEditor,
  PlaceEditor,
} from "./CatalogueEditors";
import {
  cataloguePath,
  writeCatalogue,
  type Batch,
  type BatchPreview,
  type CatalogueTab,
  type City,
  type Draft,
  type Preview,
  type Release,
  type Report,
} from "./catalogue.api";

type Page<T> = { rows: T[]; has_more: boolean };
type Action =
  | { type: "city" | "import" }
  | { type: "publish"; cityId: string; snapshot: Preview }
  | { type: "map"; cityId: string; view: MapView }
  | { type: "place"; draft: Draft | null }
  | { type: "suppress" | "approve" | "unapprove"; draft: Draft }
  | { type: "rollback"; release: Release }
  | { type: "decision"; report: Report; decision: "RESOLVED" | "REJECTED" };

const descriptions: Record<CatalogueTab, string> = {
  Catalogue: "Manage places and pickup points by city.",
  Imports: "Stage licensed place data from CSV files.",
  Review: "Review place corrections from riders and drivers.",
  Releases: "Publish approved places or restore an earlier release.",
};
const emptyMessages: Record<CatalogueTab, string> = {
  Catalogue: "No places in this city yet.",
  Imports: "No CSV imports yet.",
  Review: "No corrections reported.",
  Releases: "No releases published yet.",
};
const surfaces: Record<CatalogueTab, string> = {
  Catalogue: "places",
  Imports: "imports",
  Review: "corrections",
  Releases: "releases",
};

export function CityCataloguePage({ tab }: { tab: CatalogueTab }) {
  const [params, setParams] = useSearchParams();
  const cityPage = Math.min(
    10000,
    Math.max(1, Number(params.get("city_page")) || 1),
  );
  const cityId = params.get("city") ?? "";
  const batchId = tab === "Imports" ? params.get("batch") : null;
  const [page, setPage] = useState(1);
  const [action, setAction] = useState<Action | null>(null);
  const citiesPath = cataloguePath + `/cities?page=${cityPage}`;
  const cities = useAdminResource<Page<City>>(citiesPath);
  const cityList =
    cities.dataPath === citiesPath ? (cities.data?.rows ?? []) : [];
  const listed = cityList.find((row) => row.id === cityId);
  const selectedPath =
    cityId && !listed && cities.dataPath === citiesPath
      ? `${cataloguePath}/cities/${encodeURIComponent(cityId)}`
      : null;
  const selected = useAdminResource<City>(selectedPath);
  const selectedCity =
    selectedPath && selected.dataPath === selectedPath ? selected.data : null;
  const city = cityId ? (listed ?? selectedCity) : cityList[0];
  const cityOptions = selectedCity ? [selectedCity, ...cityList] : cityList;
  const cityPath = city ? `/cities/${city.id}` : "";
  const listPath = city
    ? cataloguePath + cityPath + `/${surfaces[tab]}?page=${page}`
    : null;
  const list =
    useAdminResource<Page<Draft | Batch | Report | Release>>(listPath);
  const previewPath =
    city && tab === "Releases"
      ? cataloguePath + cityPath + "/release-preview"
      : null;
  const preview = useAdminResource<Preview>(previewPath);
  const snapshot = preview.dataPath === previewPath ? preview.data : null;
  const rows = list.dataPath === listPath ? (list.data?.rows ?? []) : [];
  const loadingCities = cities.loading && !cityList.length;
  const hasMoreCities = cities.dataPath === citiesPath && cities.data?.has_more;
  const hasMoreRows = list.dataPath === listPath && list.data?.has_more;
  const save = useAdminSave();
  const close = () => setAction(null);
  function selectCity(cityId: string, cityPage: number) {
    const search = new URLSearchParams();
    if (cityId) search.set("city", cityId);
    if (cityPage > 1) search.set("city_page", String(cityPage));
    setParams(search);
  }
  function refresh() {
    cities.refresh();
    selected.refresh();
    list.refresh();
    preview.refresh();
  }
  function saved() {
    close();
    refresh();
  }
  function navigatePage(move: number) {
    close();
    setPage(1);
    selectCity("", cityPage + move);
  }
  const writeAndRefresh = async (path: string, data?: unknown) => {
    await writeCatalogue(cityPath + path, data);
    saved();
  };
  function openBatch(id: string) {
    if (!city) return;
    close();
    const next = new URLSearchParams(params);
    next.set("city", city.id);
    next.set("batch", id);
    setParams(next);
  }
  const openPublish = () => {
    if (!city) return;
    void save.run(
      async (signal) => {
        const fresh = await apiRequest<Preview>(
          cataloguePath + cityPath + "/release-preview",
          { signal },
        );
        if (!fresh.approved_count)
          throw new Error("Approve at least one place before publishing.");
        setAction({ type: "publish", cityId: city.id, snapshot: fresh });
      },
      () => {},
    );
  };
  function renderRow(row: Draft | Batch | Report | Release) {
    if ("data" in row) {
      const ready = row.publication_status === "READY_TO_PUBLISH";
      const pending = row.publication_status === "CHANGES_PENDING";
      const live = row.publication_status === "LIVE";
      return (
        <>
          <div className="vehicle-identity">
            <CatalogueMarkerIcon
              url={row.data.marker_icon_url}
              category={row.data.category}
              className="size-8 shrink-0"
              avatar
            />
            <EntityIdentityCopy
              title={row.data.name}
              detail={row.display_address ?? row.data.address}
            >
              {row.marker_icon_pending && !row.suppressed && (
                <p className="text-xs leading-[18px] text-muted">
                  {row.approved
                    ? "Logo change waiting for publication"
                    : "Logo change waiting for review"}
                </p>
              )}
              {row.code && (
                <span className="text-xs text-muted">{row.code}</span>
              )}
            </EntityIdentityCopy>
          </div>
          <Badge
            tone={
              row.suppressed
                ? "danger"
                : ready || pending
                  ? "warning"
                  : row.approved
                    ? "active"
                    : "inactive"
            }
          >
            {row.suppressed
              ? "Hidden"
              : live
                ? "Live"
                : ready
                  ? "Ready to publish"
                  : pending
                    ? "Changes pending"
                    : row.approved
                      ? "Approved"
                      : "Draft"}
          </Badge>
          <ActionMenu
            label={row.data.name}
            items={[
              {
                label: "Edit place",
                onSelect: () => setAction({ type: "place", draft: row }),
              },
              {
                label: row.approved ? "Return to draft" : "Approve draft",
                onSelect: () =>
                  setAction({
                    type: row.approved ? "unapprove" : "approve",
                    draft: row,
                  }),
              },
              ...(ready && !row.suppressed
                ? [
                    {
                      label: "Publish approved places",
                      onSelect: openPublish,
                      disabled: save.busy,
                    },
                  ]
                : []),
              {
                label: "Hide from the app",
                danger: true,
                disabled: row.suppressed,
                onSelect: () => setAction({ type: "suppress", draft: row }),
              },
            ]}
          />
        </>
      );
    }
    if ("source" in row)
      return (
        <>
          <div className="min-w-0 break-words">
            <p className="font-medium">{row.source.name}</p>
            <p className="text-xs text-muted">{row.row_count} candidates</p>
          </div>
          <Badge active={Boolean(row.applied_at)}>
            {row.applied_at ? "Applied" : "Staged"}
          </Badge>
          <ActionMenu
            label={`${row.source.name} import`}
            items={[
              {
                label: "View import",
                disabled: save.busy,
                onSelect: () => openBatch(row.id),
              },
            ]}
          />
        </>
      );
    if ("place_name" in row)
      return (
        <>
          <div className="min-w-0">
            <p className="font-medium">{row.place_name}</p>
            <p className="break-words text-sm text-muted">{row.message}</p>
          </div>
          <Badge
            tone={
              row.decision === "RESOLVED"
                ? "active"
                : row.decision === "REJECTED"
                  ? "inactive"
                  : "warning"
            }
          >
            {row.decision === "RESOLVED"
              ? "Resolved"
              : row.decision === "REJECTED"
                ? "Rejected"
                : "Open"}
          </Badge>
          {!row.decision && (
            <ActionMenu
              label={`${row.place_name} correction`}
              items={[
                {
                  label: "Mark resolved",
                  onSelect: () =>
                    setAction({
                      type: "decision",
                      report: row,
                      decision: "RESOLVED",
                    }),
                },
                {
                  label: "Reject",
                  onSelect: () =>
                    setAction({
                      type: "decision",
                      report: row,
                      decision: "REJECTED",
                    }),
                },
              ]}
            />
          )}
        </>
      );
    const active = snapshot?.active_release_id === row.id;
    return (
      <>
        <div className="min-w-0 break-words">
          <p className="font-medium">{row.reason}</p>
          <p className="text-xs text-muted">
            {row.place_count} places ·{" "}
            {new Date(row.created_at).toLocaleString()}
          </p>
        </div>
        <Badge active={active}>{active ? "Live" : "Previous"}</Badge>
        {!active && (
          <ActionMenu
            label={`release ${row.reason}`}
            items={[
              {
                label: "Restore release",
                disabled: !snapshot,
                onSelect: () => setAction({ type: "rollback", release: row }),
              },
            ]}
          />
        )}
      </>
    );
  }

  function exploreMap() {
    if (!city) return;
    void save.run(
      async (signal) => {
        const detail = await apiRequest<City>(cataloguePath + cityPath, {
          signal,
        });
        const view = detail.bounds
          ? boundaryView([
              [
                { longitude: detail.bounds[0], latitude: detail.bounds[1] },
                { longitude: detail.bounds[2], latitude: detail.bounds[3] },
              ],
            ])
          : overview;
        setAction({ type: "map", cityId: city.id, view });
      },
      () => {},
    );
  }

  if (batchId) {
    return (
      <ImportPreview
        key={`${cityId}/${batchId}`}
        path={
          cityPath ? `${cityPath}/imports/${encodeURIComponent(batchId)}` : null
        }
        cityName={city?.name}
        unavailable={!loadingCities && !selected.loading && !city}
        close={() => {
          const next = new URLSearchParams(params);
          next.delete("batch");
          setParams(next);
          list.refresh();
        }}
      />
    );
  }

  return (
    <div className="personal-page">
      <PageHeading
        eyebrow="App / Places"
        title="City places"
        description={descriptions[tab]}
      >
        <Button
          variant={city ? "secondary" : "primary"}
          onClick={() => setAction({ type: "city" })}
        >
          <Icon name="plus" size={16} />
          Add city
        </Button>
      </PageHeading>
      <CatalogPanel
        title={tab}
        description={city?.name ?? "Select a city to continue."}
        busy={loadingCities || list.loading || preview.loading || save.busy}
        actions={
          city && tab === "Catalogue" ? (
            <div className="ml-auto flex flex-wrap items-center justify-end gap-2">
              <Button
                variant="secondary"
                onClick={exploreMap}
                busy={save.busy}
                aria-haspopup="dialog"
              >
                <MapIcon size={16} aria-hidden="true" />
                Map
              </Button>
              <Button onClick={() => setAction({ type: "place", draft: null })}>
                <Icon name="plus" size={16} />
                Add place
              </Button>
            </div>
          ) : city && tab === "Imports" ? (
            <Button onClick={() => setAction({ type: "import" })}>
              <Icon name="upload" size={16} />
              Stage CSV
            </Button>
          ) : city && tab === "Releases" ? (
            <Button
              disabled={!snapshot?.approved_count || preview.loading}
              busy={save.busy}
              onClick={openPublish}
            >
              Publish draft
            </Button>
          ) : undefined
        }
      >
        <div className="grid gap-3 px-4 pb-4 sm:px-6">
          {cities.error && <InlineError message={cities.error} />}
          {selectedPath &&
            selected.errorPath === selectedPath &&
            selected.error && <InlineError message={selected.error} />}
          <div className="flex flex-wrap items-center gap-2">
            <FilterSelect
              label="City"
              className="max-w-full sm:min-w-52"
              value={city?.id ?? ""}
              disabled={loadingCities || !cityOptions.length}
              onChange={(event) => {
                selectCity(event.target.value, cityPage);
                setPage(1);
                close();
              }}
            >
              {!city && (
                <option value="">
                  {cityOptions.length || loadingCities
                    ? "Select city"
                    : "No cities"}
                </option>
              )}
              {cityOptions.map((entry) => (
                <option key={entry.id} value={entry.id}>
                  {entry.name}
                </option>
              ))}
            </FilterSelect>
            {(cityPage > 1 || hasMoreCities) && (
              <div className="flex items-center gap-1">
                <Button
                  variant="secondary"
                  aria-label="Previous cities"
                  disabled={loadingCities || cityPage <= 1}
                  onClick={() => navigatePage(-1)}
                >
                  <Icon name="arrowLeft" size={16} />
                </Button>
                <Button
                  variant="secondary"
                  aria-label="More cities"
                  disabled={loadingCities || !hasMoreCities}
                  onClick={() => navigatePage(1)}
                >
                  <Icon name="arrowRight" size={16} />
                </Button>
              </div>
            )}
            {snapshot && (
              <p className="text-xs leading-[18px] text-muted">
                {snapshot.draft_count} drafts · {snapshot.approved_count}{" "}
                approved · {snapshot.published_count} live
              </p>
            )}
          </div>
          {list.errorPath === listPath && list.error && (
            <InlineError message={list.error} />
          )}
          {preview.errorPath === previewPath && preview.error && (
            <InlineError message={preview.error} />
          )}
          {save.error && <InlineError message={save.error} />}
          {(loadingCities || selected.loading || list.loading) &&
          !rows.length ? (
            <TableLoading label={`Loading ${tab.toLowerCase()}`} rows={3} />
          ) : rows.length ? (
            <ul
              aria-label={tab}
              className="divide-y divide-line border-t border-line"
            >
              {rows.map((row) => (
                <li
                  key={row.id}
                  className="grid min-h-12 grid-cols-[minmax(0,1fr)_auto_32px] items-center gap-2 py-2 sm:gap-3"
                >
                  {renderRow(row)}
                </li>
              ))}
            </ul>
          ) : city && !list.error ? (
            <p className="py-3 text-sm text-muted">{emptyMessages[tab]}</p>
          ) : null}
          {(page > 1 || hasMoreRows) && (
            <nav
              aria-label={`${tab} pages`}
              className="flex items-center justify-end gap-2 border-t border-line pt-3"
            >
              <Button
                variant="secondary"
                aria-label="Previous page"
                disabled={page <= 1 || list.loading}
                onClick={() => setPage(page - 1)}
              >
                <Icon name="arrowLeft" size={16} />
              </Button>
              <span className="text-xs text-muted" aria-live="polite">
                Page {page}
              </span>
              <Button
                variant="secondary"
                aria-label="Next page"
                disabled={list.loading || !hasMoreRows}
                onClick={() => setPage(page + 1)}
              >
                <Icon name="arrowRight" size={16} />
              </Button>
            </nav>
          )}
        </div>
      </CatalogPanel>
      {action?.type === "city" && (
        <CityEditor
          close={close}
          saved={(id) => {
            setPage(1);
            selectCity(id, 1);
            saved();
          }}
        />
      )}
      {action?.type === "place" && (
        <PlaceEditor
          cityPath={cityPath}
          cityName={city?.name}
          row={action.draft}
          close={close}
          saved={saved}
        />
      )}
      {action?.type === "map" && action.cityId === city?.id && (
        <MapLocationDialog
          title={`${city.name} map`}
          initial={action.view}
          initialZoom={action.view.zoom}
          close={close}
        />
      )}
      {action?.type === "import" && (
        <ImportEditor
          cityPath={cityPath}
          close={close}
          preview={(batch) => openBatch(batch.id)}
        />
      )}
      {(action?.type === "approve" || action?.type === "unapprove") && (
        <CatalogueDecision
          title={
            action.type === "approve"
              ? "Approve place"
              : "Return place to draft"
          }
          description={action.draft.data.name}
          close={close}
          submit={(reason) =>
            writeAndRefresh(`/places/${action.draft.id}/review`, {
              version: action.draft.version,
              approved: action.type === "approve",
              reason,
            })
          }
        />
      )}
      {action?.type === "suppress" && (
        <CatalogueDecision
          title="Hide place"
          description={`${action.draft.data.name} will be removed from live search and the map.`}
          close={close}
          submit={(reason) =>
            writeAndRefresh(`/places/${action.draft.id}/suppress`, { reason })
          }
        />
      )}
      {action?.type === "publish" && action.cityId === city?.id && (
        <CatalogueDecision
          title="Publish city catalogue"
          description={`Publish ${action.snapshot.approved_count} approved places in ${city.name} to app maps and search.`}
          close={close}
          submit={(reason) =>
            writeAndRefresh("/releases", {
              version: action.snapshot.version,
              publication_version: action.snapshot.publication_version,
              reason,
            })
          }
        />
      )}
      {action?.type === "rollback" && snapshot && (
        <CatalogueDecision
          title="Restore city release"
          description={`Restore ${action.release.place_count} places from this release.`}
          close={close}
          submit={(reason) =>
            writeAndRefresh(`/releases/${action.release.id}/rollback`, {
              publication_version: snapshot.publication_version,
              reason,
            })
          }
        />
      )}
      {action?.type === "decision" && (
        <CatalogueDecision
          title="Review correction"
          description={action.report.place_name}
          close={close}
          submit={(reason) =>
            writeAndRefresh(`/corrections/${action.report.id}`, {
              decision: action.decision,
              reason,
            })
          }
        />
      )}
    </div>
  );
}

const importStatus: Record<string, string> = {
  READY: "New draft",
  UPDATE: "Update draft",
  DUPLICATE: "Duplicate · skipped",
  UNCHANGED: "Unchanged · skipped",
  OUTSIDE_CITY: "Outside city · skipped",
  IDENTITY_NOT_FOUND: "Code or ID mismatch · skipped",
  TARGET_CHANGED: "Place changed since upload · skipped",
};

function ImportPreview({
  path,
  cityName,
  unavailable,
  close,
}: {
  path: string | null;
  cityName?: string;
  unavailable: boolean;
  close: () => void;
}) {
  const save = useAdminSave();
  const url = path ? cataloguePath + path : null;
  const resource = useAdminResource<BatchPreview>(url);
  const batch = resource.dataPath === url ? resource.data : null;
  const summary = batch?.summary;
  return (
    <div className="personal-page">
      <PageHeading
        eyebrow="App / Places / Imports"
        title="Import preview"
        description={
          batch?.applied_at
            ? "Import applied. Changes are ready for review."
            : "Review which rows will create or update place drafts."
        }
      >
        <Button variant="secondary" disabled={save.busy} onClick={close}>
          <Icon name="arrowLeft" size={16} />
          Back to imports
        </Button>
        {batch && summary && !batch.applied_at && (
          <Button
            busy={save.busy}
            disabled={summary.create + summary.update === 0 || resource.loading}
            onClick={() =>
              void save.run(
                (signal) =>
                  writeCatalogue(path + "/apply", undefined, "POST", {
                    signal,
                  }),
                resource.refresh,
              )
            }
          >
            Apply import
          </Button>
        )}
      </PageHeading>
      <CatalogPanel
        title="CSV rows"
        description={cityName ?? "Selected city"}
        busy={resource.loading || save.busy}
      >
        <div className="grid gap-3 px-4 pb-4 sm:px-6">
          {(save.error || resource.error || unavailable) && (
            <InlineError
              message={
                save.error ||
                resource.error ||
                "The import city could not be opened."
              }
            />
          )}
          {batch && summary ? (
            <>
              <div className="flex flex-wrap gap-2" aria-label="Import totals">
                <Badge tone="inactive">{summary.total} rows</Badge>
                <Badge tone="active">{summary.create} new</Badge>
                <Badge tone="active">{summary.update} updates</Badge>
                <Badge tone="inactive">{summary.skipped} skipped</Badge>
                {summary.duplicates > 0 && (
                  <Badge tone="warning">{summary.duplicates} duplicates</Badge>
                )}
              </div>
              <ul
                aria-label="CSV row preview"
                className="divide-y divide-line border-y border-line"
              >
                {batch.checks.map((check) => (
                  <li
                    key={check.row}
                    className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 py-3"
                  >
                    <div className="min-w-0 flex-1 basis-52 break-words">
                      <div className="flex flex-wrap items-baseline gap-x-2">
                        <span className="text-xs text-muted">
                          Line {check.row}
                        </span>
                        <strong className="text-sm font-medium">
                          {check.name}
                        </strong>
                        {check.code && (
                          <span className="text-xs text-muted">
                            {check.code}
                          </span>
                        )}
                      </div>
                      <p className="text-xs leading-[18px] text-muted">
                        {check.address}
                      </p>
                      <p className="text-xs leading-[18px] text-muted">
                        {[
                          check.category,
                          check.locality,
                          `${check.latitude}, ${check.longitude}`,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                      {(check.aliases.length > 0 ||
                        check.external_id ||
                        check.place_id) && (
                        <p className="text-xs leading-[18px] text-muted">
                          {[
                            check.aliases.join(", "),
                            check.external_id &&
                              `Source ID ${check.external_id}`,
                            check.place_id && `Place ID ${check.place_id}`,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </p>
                      )}
                    </div>
                    <Badge
                      tone={
                        check.status === "READY" || check.status === "UPDATE"
                          ? "active"
                          : "warning"
                      }
                    >
                      {importStatus[check.status] ?? check.status}
                    </Badge>
                  </li>
                ))}
              </ul>
              {summary.total > batch.checks.length && (
                <p className="text-xs text-muted">
                  Showing first {batch.checks.length} rows ·{" "}
                  {summary.total - batch.checks.length} more
                </p>
              )}
            </>
          ) : !resource.error && !unavailable ? (
            <TableLoading label="Loading import preview" rows={3} />
          ) : null}
        </div>
      </CatalogPanel>
    </div>
  );
}
