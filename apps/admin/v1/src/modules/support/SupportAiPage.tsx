import { useState } from "react";
import { PageHeading } from "../../components/layout/PageHeading";
import {
  InlineError,
  LoadingState,
  StateCard,
} from "../../components/feedback/StateCard";
import { Icon } from "../../components/ui/Icon";
import { Button } from "../../components/ui/Button";
import { CatalogPanel, PanelNote } from "../../components/ui/CatalogPanel";
import { EditorSection, SettingRow } from "../../components/ui/EditorSection";
import { Field } from "../../components/ui/Field";
import { apiRequest } from "../../lib/api-client";
import { useAdminResource, useAdminSave } from "../../lib/useAdminResource";

type Settings = {
  enabled: boolean;
  account_context_enabled?: boolean;
  model_id: string;
  daily_limit: number;
  minute_limit: number;
  version: number;
};
type Model = {
  id: string;
  name: string;
  input_neurons_per_million: number;
  output_neurons_per_million: number;
};
type UsageRow = {
  model_id: string;
  calls: number;
  answers: number;
  no_answer: number;
  errors: number;
  in_flight: number;
  incomplete: number;
  metered: number;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_neurons: number | null;
  average_ms: number | null;
};
type Dashboard = {
  settings: Settings;
  models: Model[];
  provider_configured: boolean;
  usage: {
    day: string;
    requests: number;
    faq_replies: number;
    model_replies: number;
    account_replies?: number;
    unavailable_replies?: number;
    handoffs: number;
    provider_calls: number;
    last_minute_calls: number;
    estimated_neurons: number | null;
    models: UsageRow[];
  };
};
const path = "/admin/support/configuration/ai";
const maxDailyCalls = 2_147_483_647;
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

function showNumber(value: number | null) {
  return value === null ? "Unavailable" : number.format(value);
}

export function SupportAiPage() {
  const resource = useAdminResource<Dashboard>(path);
  const save = useAdminSave();
  const [edit, setEdit] = useState<Settings | null>(null);
  const [saved, setSaved] = useState(false);
  const heading = (
    <PageHeading
      eyebrow="Support / Configure"
      title="AI"
      description="Configure the AI assistant and review its usage."
    />
  );
  if (!resource.data) {
    return (
      <div className="personal-page">
        {heading}
        {resource.error ? (
          <StateCard
            error
            title="Could not load Support AI"
            message={resource.error}
          >
            <Button onClick={resource.refresh}>Retry</Button>
          </StateCard>
        ) : (
          <LoadingState variant="form" label="Loading Support AI" />
        )}
      </div>
    );
  }
  const { models, provider_configured, settings, usage } = resource.data;
  const draft = edit ?? settings;
  const model = models.find(({ id }) => id === draft.model_id);
  const names = new Map(models.map(({ id, name }) => [id, name]));
  const valid =
    draft.daily_limit >= 1 &&
    draft.daily_limit <= maxDailyCalls &&
    draft.minute_limit >= 1 &&
    draft.minute_limit <= 20 &&
    Number.isInteger(draft.daily_limit) &&
    Number.isInteger(draft.minute_limit);
  function update<K extends keyof Settings>(key: K, value: Settings[K]) {
    setSaved(false);
    setEdit({ ...draft, [key]: value });
  }

  return (
    <div className="personal-page">
      {heading}
      <form
        className="personal-card editor-form"
        onSubmit={(event) => {
          event.preventDefault();
          if (!edit || !valid) return;
          void save.run(
            async (signal) => {
              const value = await apiRequest<Dashboard>(path, {
                method: "PATCH",
                signal,
                data: {
                  enabled: draft.enabled,
                  account_context_enabled:
                    draft.account_context_enabled ?? true,
                  model_id: draft.model_id,
                  daily_limit: draft.daily_limit,
                  minute_limit: draft.minute_limit,
                  version: draft.version,
                },
              });
              if (!signal.aborted) resource.setData(value);
            },
            () => {
              setEdit(null);
              setSaved(true);
            },
          );
        }}
      >
        <fieldset disabled={save.busy} className="contents">
          <EditorSection title="Model and limits">
            <div className="space-y-4">
              <SettingRow
                label="Enable AI replies"
                description="Use published FAQs to help answer routine support questions."
                checked={draft.enabled}
                disabled={save.busy}
                onChange={(value) => update("enabled", value)}
              />
              <SettingRow
                label="Account lookups"
                description="Show signed-in riders and drivers their own ride, wallet and account details in support chat."
                checked={draft.account_context_enabled ?? true}
                disabled={save.busy}
                onChange={(value) => update("account_context_enabled", value)}
              />
              {!provider_configured && (
                <PanelNote>
                  Cloudflare credentials are missing or incomplete. Published
                  FAQs and agent support remain available.
                </PanelNote>
              )}
              <Field
                id="support-ai-model"
                label="Model"
                hint={
                  model &&
                  `${model.id} · ${number.format(model.input_neurons_per_million)} input / ${number.format(model.output_neurons_per_million)} output neurons per million tokens`
                }
              >
                <select
                  id="support-ai-model"
                  className="field"
                  value={draft.model_id}
                  onChange={(event) => update("model_id", event.target.value)}
                >
                  {models.map(({ id, name }) => (
                    <option key={id} value={id}>
                      {name}
                    </option>
                  ))}
                </select>
              </Field>
              <div className="form-grid">
                <Field
                  id="support-ai-minute"
                  label="Calls per minute"
                  hint="Rolling 60-second limit across all support conversations."
                >
                  <input
                    id="support-ai-minute"
                    className="field"
                    type="number"
                    min={1}
                    max={20}
                    required
                    value={draft.minute_limit || ""}
                    onChange={(event) =>
                      update("minute_limit", Number(event.target.value))
                    }
                  />
                </Field>
                <Field
                  id="support-ai-day"
                  label="Calls per day"
                  hint="Resets at midnight UTC (5:30 AM IST)."
                >
                  <input
                    id="support-ai-day"
                    className="field"
                    type="number"
                    min={1}
                    max={maxDailyCalls}
                    required
                    value={draft.daily_limit || ""}
                    onChange={(event) =>
                      update("daily_limit", Number(event.target.value))
                    }
                  />
                </Field>
              </div>
            </div>
          </EditorSection>
          {save.error && <InlineError message={save.error} />}
          {saved && (
            <p role="status" className="text-brand">
              Settings saved
            </p>
          )}
          <div className="dialog-footer">
            {edit && (
              <Button
                variant="secondary"
                onClick={() => {
                  setEdit(null);
                  save.clearError();
                }}
              >
                Discard edits
              </Button>
            )}
            <Button
              type="submit"
              busy={save.busy}
              disabled={!edit || !valid || resource.loading}
            >
              Save settings
            </Button>
          </div>
        </fieldset>
      </form>
      <CatalogPanel
        title="Today’s usage"
        description={`${usage.day} UTC · 1More Support only`}
        busy={resource.loading}
        actions={
          <Button
            variant="secondary"
            busy={resource.loading}
            disabled={save.busy}
            onClick={resource.refresh}
          >
            <Icon name="refresh" size={16} />
            Refresh usage
          </Button>
        }
      >
        {resource.error && (
          <div className="catalog-feedback">
            <InlineError message={resource.error} />
          </div>
        )}
        <dl className="grid grid-cols-2 gap-x-4 gap-y-4 px-5 py-4 sm:grid-cols-4">
          {[
            ["Assistant requests", usage.requests],
            [
              "Provider calls",
              `${usage.provider_calls} / ${settings.daily_limit}`,
            ],
            [
              "Last minute",
              `${usage.last_minute_calls} / ${settings.minute_limit}`,
            ],
            ["FAQ replies", usage.faq_replies],
            ["AI replies", usage.model_replies],
            ["Account replies", usage.account_replies ?? 0],
            ["Unavailable replies", usage.unavailable_replies ?? 0],
            ["Agent handoffs", usage.handoffs],
            [
              "Est. neurons",
              usage.estimated_neurons === null && usage.provider_calls === 0
                ? "0"
                : showNumber(usage.estimated_neurons),
            ],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="field-hint">{label}</dt>
              <dd className="mt-1 text-base font-semibold tabular-nums">
                {value}
              </dd>
            </div>
          ))}
        </dl>
        {usage.models.length > 0 ? (
          <div className="table-scroll">
            <table className="catalog-table">
              <thead>
                <tr>
                  {[
                    "Model",
                    "Calls",
                    "Answer / fallback / error",
                    "Input / output tokens",
                    "Est. neurons",
                    "Avg. latency",
                  ].map((header) => (
                    <th scope="col" key={header}>
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {usage.models.map((row) => (
                  <tr key={row.model_id} className="tabular-nums">
                    <td className="font-semibold">
                      {names.get(row.model_id) ?? row.model_id}
                    </td>
                    <td>
                      {row.calls}
                      {row.in_flight + row.incomplete > 0 && (
                        <div className="table-subtitle">
                          {row.in_flight} in progress · {row.incomplete}{" "}
                          incomplete
                        </div>
                      )}
                    </td>
                    <td>
                      {row.answers} / {row.no_answer} / {row.errors}
                    </td>
                    <td>
                      {showNumber(row.input_tokens)} /{" "}
                      {showNumber(row.output_tokens)}
                      <div className="table-subtitle">
                        {row.metered} of {row.calls} calls metered
                      </div>
                    </td>
                    <td>{showNumber(row.estimated_neurons)}</td>
                    <td>
                      {row.average_ms === null
                        ? "Unavailable"
                        : `${number.format(row.average_ms)} ms`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <StateCard
            title="No model calls today"
            message="Usage will appear after the assistant calls a model."
          />
        )}
        <div className="catalog-pagination">
          Token counts come from Cloudflare responses when available. Neurons
          estimate this feature’s compute usage. Workers Free includes 10,000
          neurons per day across the Cloudflare account.
        </div>
      </CatalogPanel>
    </div>
  );
}
