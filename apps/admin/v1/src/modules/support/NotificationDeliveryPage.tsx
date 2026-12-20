import { StateCard, LoadingState } from "../../components/feedback/StateCard";
import { PageHeading } from "../../components/layout/PageHeading";
import { Button } from "../../components/ui/Button";
import { CatalogPanel } from "../../components/ui/CatalogPanel";
import { useAdminResource } from "../../lib/useAdminResource";

const metrics = [
  ["queued", "Queued"],
  ["retrying", "Retrying"],
  ["accepted", "Accepted by Firebase"],
  ["failed", "Failed"],
  ["expired", "Expired"],
  ["revoked", "Invalid device token"],
] as const;

type DeliveryMetrics = Record<(typeof metrics)[number][0], number> & {
  window_days: number;
  oldest_available_at: string | null;
};

export function NotificationDeliveryPage() {
  const { data, error, loading, refresh } = useAdminResource<DeliveryMetrics>(
    "/admin/notifications/metrics",
  );

  return (
    <div className="personal-page">
      <PageHeading
        eyebrow="Support / Configure"
        title="Notification delivery"
        description="Review queued notifications and delivery outcomes."
      />
      {!data ? (
        error ? (
          <StateCard title="Could not load delivery metrics" message={error} error>
            <Button onClick={refresh}>Retry</Button>
          </StateCard>
        ) : (
          <LoadingState variant="form" label="Loading notification delivery" />
        )
      ) : (
        <CatalogPanel
          title="Push delivery"
          description={`Delivery records for the last ${data.window_days} days. Firebase acceptance confirms provider receipt.`}
          busy={loading}
          actions={<Button onClick={refresh} disabled={loading}>Refresh</Button>}
        >
          {error && <p role="alert">{error}</p>}
          <dl>
            {metrics.map(([key, label]) => (
              <div className="visibility-row" key={key}>
                <dt>{label}</dt>
                <dd>{data[key].toLocaleString()}</dd>
              </div>
            ))}
            <div className="visibility-row">
              <dt>Oldest queued delivery available at</dt>
              <dd>
                {data.oldest_available_at
                  ? new Date(data.oldest_available_at).toLocaleString()
                  : "Queue empty"}
              </dd>
            </div>
          </dl>
        </CatalogPanel>
      )}
    </div>
  );
}
