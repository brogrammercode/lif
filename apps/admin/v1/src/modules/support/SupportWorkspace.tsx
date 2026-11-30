import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { PageHeading } from "../../components/layout/PageHeading";
import {
  InlineError,
  LoadingState,
  StateCard,
} from "../../components/feedback/StateCard";
import { ActionMenu } from "../../components/ui/ActionMenu";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { CatalogPanel, PanelNote } from "../../components/ui/CatalogPanel";
import { Dialog } from "../../components/ui/Dialog";
import { Field } from "../../components/ui/Field";
import { Icon } from "../../components/ui/Icon";
import {
  FilterSelect,
  ManagementToolbar,
} from "../../components/ui/ManagementControls";
import { apiRequest } from "../../lib/api-client";
import {
  useAdminResource,
  useAdminSave,
  useDebouncedText,
} from "../../lib/useAdminResource";
import { useAuth } from "../auth/AuthProvider";
import { SUPPORT_FAQS_PATH } from "./support.routes";

const pageSize = 25;
const faqEndpoint = "/admin/support/faqs";
const ticketEndpoint = "/admin/support/tickets";
const languages = [
  ["en", "English"],
  ["hinglish", "Hinglish"],
  ["hi", "Hindi"],
] as const;
const languageName = new Map<string, string>(languages);
const labels: Record<string, string> = {
  INFORMATION: "Question",
  GENERAL: "Complaint",
  ASSISTANT: "AI assistant",
  AGENT_QUEUE: "Unassigned",
  AGENT_ASSIGNED: "Assigned",
  USER: "Customer",
  AGENT: "Agent",
  SYSTEM: "System",
};
const label = (value: string) =>
  labels[value] ??
  value
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/^./, (letter) => letter.toUpperCase());

function formatTime(value?: string) {
  if (!value) return "—";
  return new Date(value).toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function SupportPagination({
  page,
  hasNext,
  busy,
  onPage,
}: {
  page: number;
  hasNext: boolean;
  busy: boolean;
  onPage: (page: number) => void;
}) {
  if (page === 1 && !hasNext) return null;
  return (
    <div className="catalog-pagination justify-end">
      <div>
        <Button
          variant="secondary"
          aria-label="Previous page"
          disabled={page === 1 || busy}
          onClick={() => onPage(page - 1)}
        >
          <Icon name="arrowLeft" size={16} />
        </Button>
        <span>Page {page}</span>
        <Button
          variant="secondary"
          aria-label="Next page"
          disabled={!hasNext || busy}
          onClick={() => onPage(page + 1)}
        >
          <Icon name="arrowRight" size={16} />
        </Button>
      </div>
    </div>
  );
}

type Draft = {
  locale: string;
  category: string;
  question: string;
  answer: string;
};
type Article = Draft & {
  id: string;
  state: "DRAFT" | "PUBLISHED" | "ARCHIVED";
  revision: number;
  updated_at?: string;
};
type FaqSource = { source: string; answer: string };
const emptyDraft = (locale: string): Draft => ({
  locale,
  category: "",
  question: "",
  answer: "",
});

export function SupportFaqPage() {
  const location = useLocation();
  return (
    <FaqWorkspace
      key={location.key}
      source={location.state as FaqSource | null}
    />
  );
}

function FaqWorkspace({ source }: { source: FaqSource | null }) {
  const [locale, setLocale] = useState("en");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const query = useDebouncedText(search);
  const [editor, setEditor] = useState<{
    article?: Article;
    sourceId?: string;
    draft: Draft;
  } | null>(() =>
    source
      ? {
          sourceId: source.source,
          draft: { ...emptyDraft("en"), answer: source.answer },
        }
      : null,
  );
  const save = useAdminSave();
  const path =
    faqEndpoint +
    "?" +
    new URLSearchParams({ locale, page: String(page), q: query });
  const resource = useAdminResource<Article[]>(path);
  const data = resource.dataPath === path ? resource.data : null;
  const rows = data ?? [];
  const busy = resource.loading || query !== search.trim();
  const draft = editor?.draft;
  const article = editor?.article;
  const valid =
    draft &&
    draft.category.trim().length > 0 &&
    draft.question.trim().length >= 8 &&
    draft.answer.trim().length >= 12;

  function close() {
    setEditor(null);
    save.clearError();
  }

  function submit(action: "SAVE" | "PUBLISH" | "ARCHIVE") {
    if (!editor || (!valid && action !== "ARCHIVE")) return;
    const {
      locale: editLocale,
      category,
      question,
      answer,
    } = action === "ARCHIVE" && article ? article : editor.draft;
    const content = { locale: editLocale, category, question, answer };
    void save.run(
      (signal) =>
        apiRequest<Article>(
          article
            ? faqEndpoint + "/" + encodeURIComponent(article.id)
            : faqEndpoint,
          {
            method: article ? "PATCH" : "POST",
            signal,
            data: article
              ? { ...content, revision: article.revision, action }
              : { ...content, source_message_id: editor.sourceId },
          },
        ),
      () => {
        close();
        setLocale(editLocale);
        setPage(1);
        resource.refresh();
      },
    );
  }

  function update(key: keyof Draft, value: string) {
    setEditor(
      (current) =>
        current && { ...current, draft: { ...current.draft, [key]: value } },
    );
  }

  function open(item?: Article) {
    save.clearError();
    setEditor({
      article: item,
      draft: item
        ? {
            locale: item.locale,
            category: item.category,
            question: item.question,
            answer: item.answer,
          }
        : emptyDraft(locale),
    });
  }

  return (
    <div className="catalog-page">
      <PageHeading
        eyebrow="Support / Help Desk"
        title="FAQs"
        description="Manage the answers available in the app and to the support assistant."
      />
      <CatalogPanel
        title="Help articles"
        description="Review and publish answers by language."
        busy={busy}
        actions={
          <Button onClick={() => open()}>
            <Icon name="plus" size={16} /> New FAQ
          </Button>
        }
        toolbar={
          <ManagementToolbar
            value={search}
            onChange={(value) => {
              setSearch(value);
              setPage(1);
            }}
            placeholder="Search FAQs"
            refresh={resource.refresh}
            busy={busy}
          >
            <FilterSelect
              label="FAQ language"
              value={locale}
              onChange={(event) => {
                setLocale(event.target.value);
                setPage(1);
              }}
            >
              {languages.map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </FilterSelect>
          </ManagementToolbar>
        }
        footer={
          (!resource.error || data) && (
            <SupportPagination
              page={page}
              hasNext={rows.length === pageSize}
              busy={busy}
              onPage={setPage}
            />
          )
        }
      >
        {resource.error && data ? (
          <div className="catalog-feedback">
            <InlineError message={resource.error} />
          </div>
        ) : null}
        {!data && resource.error ? (
          <StateCard error title="Could not load FAQs" message={resource.error}>
            <Button onClick={resource.refresh}>Retry</Button>
          </StateCard>
        ) : !data ? (
          <LoadingState variant="table" label="Loading FAQs" />
        ) : !rows.length ? (
          <StateCard
            title={query ? "No matching articles" : "No articles"}
            message={
              query
                ? "Try a different search."
                : "Create an FAQ draft to get started."
            }
          />
        ) : (
          <div className="table-scroll">
            <table className="catalog-table">
              <thead>
                <tr>
                  <th scope="col">Question</th>
                  <th scope="col">Category</th>
                  <th scope="col">Status</th>
                  <th scope="col">Updated</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((item) => (
                  <tr key={item.id}>
                    <td className="max-w-sm break-words">
                      <strong>{item.question}</strong>
                      <span className="table-subtitle">
                        {languageName.get(item.locale) ?? item.locale}
                      </span>
                    </td>
                    <td>{item.category}</td>
                    <td>
                      <Badge
                        tone={
                          item.state === "PUBLISHED"
                            ? "active"
                            : item.state === "DRAFT"
                              ? "warning"
                              : "inactive"
                        }
                      >
                        {label(item.state)}
                      </Badge>
                    </td>
                    <td>{formatTime(item.updated_at)}</td>
                    <td>
                      <ActionMenu
                        label={item.question}
                        items={[
                          {
                            label: "Review FAQ",
                            icon: "edit",
                            onSelect: () => open(item),
                          },
                        ]}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CatalogPanel>
      {editor && draft && (
        <Dialog
          compact
          title={article ? "Review FAQ" : "New FAQ"}
          busy={save.busy}
          onClose={close}
        >
          <form
            className="finance-dialog-form"
            onSubmit={(event) => {
              event.preventDefault();
              submit("SAVE");
            }}
          >
            <fieldset className="trip-dialog-body" disabled={save.busy}>
              {editor.sourceId && (
                <PanelNote>
                  Make the answer reusable by removing private case details.
                </PanelNote>
              )}
              <div className="form-grid">
                <Field id="faq-edit-locale" label="Language">
                  <select
                    className="field"
                    id="faq-edit-locale"
                    value={draft.locale}
                    onChange={(event) => update("locale", event.target.value)}
                  >
                    {languages.map(([value, text]) => (
                      <option key={value} value={value}>
                        {text}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field id="faq-category" label="Category">
                  <input
                    className="field"
                    id="faq-category"
                    required
                    maxLength={50}
                    value={draft.category}
                    onChange={(event) => update("category", event.target.value)}
                  />
                </Field>
              </div>
              <Field id="faq-question" label="Question">
                <input
                  className="field"
                  id="faq-question"
                  required
                  minLength={8}
                  maxLength={180}
                  value={draft.question}
                  onChange={(event) => update("question", event.target.value)}
                />
              </Field>
              <Field id="faq-answer" label="Answer">
                <textarea
                  className="field"
                  id="faq-answer"
                  required
                  minLength={12}
                  maxLength={3000}
                  rows={5}
                  value={draft.answer}
                  onChange={(event) => update("answer", event.target.value)}
                />
              </Field>
              {save.error && <InlineError message={save.error} />}
            </fieldset>
            <div className="dialog-footer">
              {article?.state === "PUBLISHED" && (
                <Button
                  variant="secondary"
                  disabled={save.busy}
                  onClick={() => submit("ARCHIVE")}
                >
                  Archive
                </Button>
              )}
              <Button variant="secondary" disabled={save.busy} onClick={close}>
                Cancel
              </Button>
              <Button
                type="submit"
                variant={article ? "secondary" : "primary"}
                busy={save.busy && !article}
                disabled={!valid || save.busy}
              >
                Save draft
              </Button>
              {article && (
                <Button
                  busy={save.busy}
                  disabled={!valid}
                  onClick={() => submit("PUBLISH")}
                >
                  Publish
                </Button>
              )}
            </div>
          </form>
        </Dialog>
      )}
    </div>
  );
}

type Case = {
  id: string;
  subject: string;
  category: string;
  status: string;
  routing: string;
  priority: string;
  version: number;
  updated_at?: string;
  assigned_agent_id: string | null;
  assignee_active?: boolean;
  customer_name: string | null;
  assigned_agent_name: string | null;
  ride_id?: string | null;
  messages?: {
    id: string;
    sender_kind: string;
    visibility: string;
    body: string;
    created_at?: string;
  }[];
};

function CaseStatus({ status }: { status: string }) {
  return (
    <Badge
      tone={
        status === "RESOLVED"
          ? "active"
          : status === "WAITING_FOR_USER"
            ? "warning"
            : "inactive"
      }
    >
      {label(status)}
    </Badge>
  );
}

export function SupportInboxPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [view, setView] = useState("OPEN");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Case | null>(null);
  const [body, setBody] = useState("");
  const save = useAdminSave();
  const listPath = ticketEndpoint + "?view=" + view + "&page=" + page;
  const detailPath =
    selected && ticketEndpoint + "/" + encodeURIComponent(selected.id);
  const list = useAdminResource<Case[]>(listPath);
  const detail = useAdminResource<Case>(detailPath);
  const data = list.dataPath === listPath ? list.data : null;
  const rows = data ?? [];
  const ticket = detail.dataPath === detailPath ? detail.data : null;
  const active = ticket && !["RESOLVED", "CLOSED"].includes(ticket.status);
  const ownsCase = ticket?.assigned_agent_id === user?.id;
  const canClaim =
    ticket &&
    ticket.routing !== "ASSISTANT" &&
    (!ticket.assigned_agent_id || ticket.assignee_active === false);

  function close() {
    setSelected(null);
    setBody("");
    save.clearError();
  }

  function action(name: "CLAIM" | "REPLY" | "NOTE" | "WAIT" | "RESOLVE") {
    if (
      !detailPath ||
      !ticket ||
      detail.loading ||
      (name !== "CLAIM" && !body.trim())
    )
      return;
    void save.run(
      (signal) =>
        apiRequest(detailPath, {
          method: "PATCH",
          signal,
          data: {
            action: name,
            version: ticket.version,
            ...(name === "CLAIM" ? {} : { body }),
          },
        }),
      () => {
        setBody("");
        list.refresh();
        detail.refresh();
      },
    );
  }

  return (
    <div className="catalog-page">
      <PageHeading
        eyebrow="Support / Help Desk"
        title="Inbox"
        description="Review support requests and reply to riders and drivers."
      />
      <CatalogPanel
        title="Support cases"
        description="Track open conversations and resolved cases."
        busy={list.loading}
        toolbar={
          <div className="review-toolbar">
            <Field id="support-view" label="Case status">
              <select
                id="support-view"
                className="field"
                value={view}
                onChange={(event) => {
                  setView(event.target.value);
                  setPage(1);
                }}
              >
                <option value="OPEN">Open</option>
                <option value="RESOLVED">Resolved</option>
                <option value="ALL">All cases</option>
              </select>
            </Field>
            <Button
              variant="secondary"
              busy={list.loading}
              onClick={list.refresh}
            >
              <Icon name="refresh" size={16} /> Refresh cases
            </Button>
          </div>
        }
        footer={
          (!list.error || data) && (
            <SupportPagination
              page={page}
              hasNext={rows.length === pageSize}
              busy={list.loading}
              onPage={setPage}
            />
          )
        }
      >
        {list.error && data ? (
          <div className="catalog-feedback">
            <InlineError message={list.error} />
          </div>
        ) : null}
        {!data && list.error ? (
          <StateCard
            error
            title="Could not load support cases"
            message={list.error}
          >
            <Button onClick={list.refresh}>Retry</Button>
          </StateCard>
        ) : !data ? (
          <LoadingState variant="table" label="Loading cases" />
        ) : !rows.length ? (
          <StateCard
            title="No cases"
            message="Cases matching this status will appear here."
          />
        ) : (
          <div className="table-scroll">
            <table className="catalog-table">
              <thead>
                <tr>
                  <th scope="col">Case</th>
                  <th scope="col">Customer</th>
                  <th scope="col">Assigned to</th>
                  <th scope="col">Priority</th>
                  <th scope="col">Status</th>
                  <th scope="col">Updated</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id}>
                    <td className="max-w-xs break-words">
                      <strong>{row.subject}</strong>
                      <span className="table-subtitle">
                        {label(row.category)}
                      </span>
                    </td>
                    <td>{row.customer_name || "—"}</td>
                    <td>
                      {row.assignee_active === false && row.assigned_agent_id
                        ? "Needs assignment"
                        : row.assigned_agent_name || label(row.routing)}
                    </td>
                    <td>
                      <Badge
                        tone={
                          row.priority === "URGENT"
                            ? "danger"
                            : row.priority === "HIGH"
                              ? "warning"
                              : "inactive"
                        }
                      >
                        {label(row.priority)}
                      </Badge>
                    </td>
                    <td>
                      <CaseStatus status={row.status} />
                    </td>
                    <td>{formatTime(row.updated_at)}</td>
                    <td>
                      <ActionMenu
                        label={row.subject}
                        items={[
                          {
                            label: "Open conversation",
                            icon: "message",
                            onSelect: () => setSelected(row),
                          },
                        ]}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CatalogPanel>
      {selected && (
        <Dialog
          compact
          title={selected.subject}
          description={[selected.customer_name, label(selected.category)]
            .filter(Boolean)
            .join(" · ")}
          busy={save.busy}
          onClose={close}
        >
          <div className="trip-dialog-body">
            {!ticket && detail.error && (
              <StateCard
                error
                title="Could not load the conversation"
                message={detail.error}
              >
                <Button onClick={detail.refresh}>Retry</Button>
              </StateCard>
            )}
            {!ticket && !detail.error && (
              <LoadingState variant="form" label="Loading conversation" />
            )}
            {ticket && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <CaseStatus status={ticket.status} />
                    <span className="field-hint">
                      {ticket.assigned_agent_name || label(ticket.routing)}
                    </span>
                    {ticket.ride_id && (
                      <span className="field-hint">Ride {ticket.ride_id}</span>
                    )}
                  </div>
                  <Button
                    variant="ghost"
                    busy={detail.loading}
                    disabled={save.busy}
                    onClick={detail.refresh}
                  >
                    <Icon name="refresh" size={15} /> Reload case
                  </Button>
                </div>
                {detail.error && <InlineError message={detail.error} />}
                {ticket.messages?.length ? (
                  <ol className="divide-y rounded-lg border border-line">
                    {ticket.messages.map((message) => (
                      <li className="space-y-1 px-3 py-2.5" key={message.id}>
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          {message.visibility === "INTERNAL" ? (
                            <Badge tone="warning">Private note</Badge>
                          ) : (
                            <strong>{label(message.sender_kind)}</strong>
                          )}
                          {message.created_at && (
                            <time
                              dateTime={message.created_at}
                              className="field-hint"
                            >
                              {formatTime(message.created_at)}
                            </time>
                          )}
                        </div>
                        <p className="whitespace-pre-wrap break-words">
                          {message.body}
                        </p>
                        {ticket.category === "INFORMATION" &&
                          message.sender_kind === "ASSISTANT" &&
                          message.visibility === "PUBLIC" && (
                            <Button
                              variant="ghost"
                              disabled={save.busy}
                              onClick={() =>
                                navigate(SUPPORT_FAQS_PATH, {
                                  state: {
                                    source: message.id,
                                    answer: message.body,
                                  },
                                })
                              }
                            >
                              Save as FAQ draft
                            </Button>
                          )}
                      </li>
                    ))}
                  </ol>
                ) : (
                  <StateCard
                    title="No messages"
                    message="Messages for this case will appear here."
                  />
                )}
                {active && ownsCase && (
                  <Field id="support-reply" label="Reply or note">
                    <textarea
                      id="support-reply"
                      className="field"
                      rows={3}
                      maxLength={5000}
                      disabled={save.busy}
                      value={body}
                      onChange={(event) => setBody(event.target.value)}
                    />
                  </Field>
                )}
                {save.error && <InlineError message={save.error} />}
              </>
            )}
          </div>
          <div className="dialog-footer">
            <Button variant="secondary" disabled={save.busy} onClick={close}>
              Close
            </Button>
            {active && canClaim && (
              <Button
                busy={save.busy}
                disabled={detail.loading}
                onClick={() => action("CLAIM")}
              >
                Claim case
              </Button>
            )}
            {active &&
              !canClaim &&
              ownsCase &&
              (
                [
                  ["NOTE", "Add private note"],
                  ["WAIT", "Wait for user"],
                  ["RESOLVE", "Resolve"],
                  ["REPLY", "Send reply"],
                ] as const
              ).map(([name, text]) => (
                <Button
                  key={name}
                  variant={name === "REPLY" ? "primary" : "secondary"}
                  busy={name === "REPLY" && save.busy}
                  disabled={!body.trim() || save.busy || detail.loading}
                  onClick={() => action(name)}
                >
                  {text}
                </Button>
              ))}
          </div>
        </Dialog>
      )}
    </div>
  );
}
