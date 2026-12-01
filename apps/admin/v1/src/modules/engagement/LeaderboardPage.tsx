import { useState } from "react";
import { InlineError, StateCard } from "../../components/feedback/StateCard";
import { PageHeading } from "../../components/layout/PageHeading";
import { Avatar } from "../../components/ui/Avatar";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { CatalogPanel } from "../../components/ui/CatalogPanel";
import { Field } from "../../components/ui/Field";
import { Skeleton } from "../../components/ui/Skeleton";
import { useAdminResource } from "../../lib/useAdminResource";

import type { LeaderboardPeriod as Period } from "./leaderboard.routes";
type Role = "RIDER" | "DRIVER";
type Standing = {
  user_id: string;
  name: string;
  avatar_url: string | null;
  rank: number;
  streak: number;
};
type PublishedBoard = {
  rows: Standing[];
  periods: string[];
  period_start: string | null;
  refreshed_at: string | null;
  has_more: boolean;
};

const ist = "Asia/Kolkata";
const updateFormat = new Intl.DateTimeFormat("en-IN", {
  timeZone: ist,
  dateStyle: "medium",
  timeStyle: "short",
});
const monthFormat = new Intl.DateTimeFormat("en", {
  timeZone: ist,
  month: "short",
  year: "numeric",
});
function label(period: Period, date: string) {
  if (period === "yearly") return date.slice(0, 4);
  const [month, year] = monthFormat.format(new Date(date)).split(" ");
  return `${month}, ${year}`;
}
const days = (streak: number) => `${streak} ${streak === 1 ? "day" : "days"}`;

function Profile({ row }: { row: Standing }) {
  const [first, last] = row.name.split(" ");
  return (
    <Avatar
      user={{
        first_name: first ?? "",
        last_name: last ?? "",
        email: "",
        avatar_url: row.avatar_url,
      }}
    />
  );
}

function Podium({ rows }: { rows: Standing[] }) {
  return (
    <div
      aria-label="Top standings"
      className="mx-auto grid max-w-md grid-cols-3 items-end gap-2 px-1 pt-1"
    >
      {[1, 0, 2].map((place) => {
        const row = rows[place];
        return row ? (
          <div
            key={place}
            className="grid min-w-0 justify-items-center gap-1.5 text-center"
          >
            <Profile row={row} />
            <span
              className="w-full truncate text-sm font-medium"
              title={row.name}
            >
              {row.name}
            </span>
            <span className="text-xs text-muted">{days(row.streak)}</span>
            <span
              className={`grid w-full place-items-center rounded-t-lg border border-line bg-canvas text-xl font-semibold text-brand ${place === 0 ? "h-14" : place === 1 ? "h-11" : "h-9"}`}
            >
              #{row.rank}
            </span>
          </div>
        ) : (
          <div key={place} />
        );
      })}
    </div>
  );
}

export function LeaderboardPage({ period }: { period: Period }) {
  const [role, setRole] = useState<Role>("RIDER");
  const [start, setStart] = useState("");
  const [page, setPage] = useState(1);
  const query = new URLSearchParams({ period, role, page: String(page) });
  if (start) query.set("period_start", start);
  const path = `/admin/leaderboard?${query}`;
  const resource = useAdminResource<PublishedBoard>(path);
  const board = resource.dataPath === path ? resource.data : null;
  const error = resource.errorPath === path ? resource.error : null;
  const periods = resource.data?.periods ?? [];
  const refreshed = board?.refreshed_at;
  return (
    <div className="personal-page">
      <PageHeading
        eyebrow="App / Leaderboard"
        title="Leaderboard"
        description="Compare completed-ride streaks for riders and drivers."
      />
      <CatalogPanel
        title={`${period.charAt(0).toUpperCase()}${period.slice(1)} standings`}
        description={
          period === "weekly"
            ? "Rolling seven days"
            : "Published calendar standings"
        }
        busy={resource.loading}
      >
        <div className="grid gap-3 px-4 pb-4">
          <div className="flex flex-wrap items-end gap-3">
            <Field id="leaderboard-role" label="Accounts">
              <select
                id="leaderboard-role"
                className="field"
                value={role}
                onChange={(event) => {
                  setRole(event.target.value === "DRIVER" ? "DRIVER" : "RIDER");
                  setPage(1);
                }}
              >
                <option value="RIDER">Riders</option>
                <option value="DRIVER">Drivers</option>
              </select>
            </Field>
            {period !== "weekly" && (
              <Field
                id="leaderboard-period"
                label={period === "monthly" ? "Month" : "Year"}
              >
                <select
                  id="leaderboard-period"
                  className="field"
                  value={start || periods[0] || ""}
                  disabled={!periods.length}
                  onChange={(event) => {
                    setStart(event.target.value);
                    setPage(1);
                  }}
                >
                  {!periods.length && (
                    <option value="">No published periods</option>
                  )}
                  {periods.map((date) => (
                    <option key={date} value={date}>
                      {label(period, date)}
                    </option>
                  ))}
                </select>
              </Field>
            )}
            {refreshed && (
              <span className="pb-2 text-xs text-muted">
                Updated{" "}
                <time dateTime={refreshed}>
                  {updateFormat.format(new Date(refreshed))} IST
                </time>
              </span>
            )}
          </div>
          {error && <InlineError message={error} />}
          {error && (
            <Button variant="secondary" onClick={resource.refresh}>
              Retry
            </Button>
          )}
          {!board && !error && (
            <div
              role="status"
              aria-label="Loading standings"
              className="grid gap-2"
            >
              <Skeleton className="mx-auto h-28 w-full max-w-md" />
              {[0, 1, 2].map((index) => (
                <Skeleton key={index} className="h-11 w-full" />
              ))}
            </div>
          )}
          {board && !board.rows.length && !error && (
            <StateCard
              title={
                refreshed ? "No ranked accounts" : "No standings published"
              }
              message={
                refreshed
                  ? "No completed rides for the selected accounts and period."
                  : "The daily refresh publishes standings at 05:00 IST."
              }
            />
          )}
          {board && board.rows.length > 0 && (
            <>
              {page === 1 && <Podium rows={board.rows.slice(0, 3)} />}
              <ol
                aria-label="Rankings"
                className="divide-y divide-line rounded-xl border border-line"
              >
                {board.rows.map((row) => (
                  <li
                    key={row.user_id}
                    className="flex items-center gap-3 px-3 py-2"
                  >
                    <span className="w-10 shrink-0 text-sm font-semibold tabular-nums text-brand">
                      #{row.rank}
                    </span>
                    <Profile row={row} />
                    <span className="min-w-0 flex-1 break-words text-sm font-medium">
                      {row.name}
                    </span>
                    <Badge>{days(row.streak)}</Badge>
                  </li>
                ))}
              </ol>
            </>
          )}
          {(page > 1 || board?.has_more) && (
            <div className="flex items-center justify-between gap-2">
              <Button
                variant="secondary"
                disabled={page === 1 || resource.loading}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </Button>
              <span className="text-xs text-muted">Page {page}</span>
              <Button
                variant="secondary"
                disabled={!board?.has_more || resource.loading}
                onClick={() => setPage(page + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      </CatalogPanel>
    </div>
  );
}
