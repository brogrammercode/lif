import { useState } from "react";
import { InlineError } from "../../components/feedback/StateCard";
import { Avatar } from "../../components/ui/Avatar";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Field } from "../../components/ui/Field";
import { Skeleton } from "../../components/ui/Skeleton";
import { useAdminResource, useDebouncedText } from "../../lib/useAdminResource";
import { USERS_API, USERS_PAGE_SIZE } from "../users/users.constant";
import { userName, type UserList, type UserSummary } from "../users/users.type";

type Account = UserSummary & { phone_e164?: string | null };

function Identity({ account }: { account: Account }) {
  return (
    <div className="flex min-w-0 items-center gap-2">
      <Avatar user={account} />
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="break-words font-semibold">{userName(account)}</span>
          <Badge tone={account.role === "DRIVER" ? "active" : "inactive"}>
            {account.role === "DRIVER"
              ? "Driver"
              : account.role === "RIDER"
                ? "Rider"
                : account.role}
          </Badge>
        </div>
        <p className="field-hint break-all">
          {account.email || account.phone_e164 || "No email"}
        </p>
      </div>
    </div>
  );
}

export function AudiencePicker({
  id,
  label,
  ids,
  known,
  onChange,
  disabled,
}: {
  id: string;
  label: string;
  ids: string[];
  known: Account[];
  onChange: (ids: string[]) => void;
  disabled: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Record<string, Account>>({});
  const term = useDebouncedText(query);
  const requestTerm = query.trim();
  const path =
    open && term === requestTerm
      ? `${USERS_API}?${new URLSearchParams({ query: term, account_type: "all", page: String(page), page_size: String(USERS_PAGE_SIZE) })}`
      : null;
  const resource = useAdminResource<UserList>(path);
  const result = path && resource.dataPath === path ? resource.data : null;
  const error = path && resource.errorPath === path ? resource.error : null;
  const accounts =
    result?.users.filter(
      (account) => account.role === "RIDER" || account.role === "DRIVER",
    ) ?? [];
  const knownById = new Map(known.map((account) => [account.id, account]));
  return (
    <div className="grid min-w-0 gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold">
          {label} ({ids.length})
        </span>
        <Button
          variant="secondary"
          disabled={disabled}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open
            ? "Done"
            : label === "Selected accounts"
              ? "Select accounts"
              : "Exclude accounts"}
        </Button>
      </div>
      {ids.length > 0 && (
        <ul className="max-h-40 divide-y divide-line overflow-auto rounded-lg border border-line">
          {ids.map((key) => {
            const account = selected[key] ?? knownById.get(key);
            return (
              <li
                key={key}
                className="flex items-center justify-between gap-2 px-2 py-1.5"
              >
                {account ? (
                  <Identity account={account} />
                ) : (
                  <span className="min-w-0 break-all text-xs">
                    Account {key}
                  </span>
                )}
                <Button
                  variant="ghost"
                  disabled={disabled}
                  aria-label={`Remove ${account ? userName(account) : key} from ${label.toLowerCase()}`}
                  onClick={() => onChange(ids.filter((value) => value !== key))}
                >
                  Remove
                </Button>
              </li>
            );
          })}
        </ul>
      )}
      {open && (
        <div className="grid gap-2 rounded-lg border border-line p-2">
          <Field id={id} label={`Search ${label.toLowerCase()}`}>
            <input
              id={id}
              className="field"
              value={query}
              disabled={disabled}
              placeholder="Name, email, phone or ID"
              onChange={(event) => {
                setPage(1);
                setQuery(event.target.value);
              }}
            />
          </Field>
          {error && <InlineError message={error} />}
          {error && (
            <Button variant="secondary" onClick={resource.refresh}>
              Retry
            </Button>
          )}
          {!result && !error && <Skeleton className="h-12 w-full" />}
          {result && accounts.length === 0 && (
            <p className="field-hint">No matching riders or drivers.</p>
          )}
          {accounts.length > 0 && (
            <ul className="max-h-52 divide-y divide-line overflow-auto">
              {accounts.map((account) => (
                <li
                  key={account.id}
                  className="flex items-center justify-between gap-2 px-1 py-1.5"
                >
                  <Identity account={account} />
                  <Button
                    variant="secondary"
                    disabled={
                      disabled || ids.includes(account.id) || ids.length >= 500
                    }
                    aria-label={`Add ${userName(account)} to ${label.toLowerCase()}`}
                    onClick={() => {
                      setSelected((previous) => ({
                        ...previous,
                        [account.id]: account,
                      }));
                      onChange([...ids, account.id]);
                    }}
                  >
                    {ids.includes(account.id) ? "Added" : "Add"}
                  </Button>
                </li>
              ))}
            </ul>
          )}
          {result && result.total > result.page_size && (
            <div className="flex justify-between gap-2">
              <Button
                variant="ghost"
                disabled={disabled || page <= 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </Button>
              <Button
                variant="ghost"
                disabled={disabled || page * result.page_size >= result.total}
                onClick={() => setPage(page + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
