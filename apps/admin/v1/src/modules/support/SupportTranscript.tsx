import { useLayoutEffect, useRef, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { Avatar } from "../../components/ui/Avatar";
import { Button } from "../../components/ui/Button";
import "./support-chat.css";

export type SupportMessage = {
  id: string;
  author_id?: string | null;
  sender_kind: string;
  agent_name?: string | null;
  agent_avatar_url?: string | null;
  faq_candidate?: boolean;
  visibility: string;
  body: string;
  created_at?: string;
};

const clock = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

export function SupportTranscript({
  messages,
  customer,
  customerAvatar,
  actor,
  followReply,
  receipts,
  onSeen,
  saveFaq,
  busy,
}: {
  messages: SupportMessage[];
  customer: string | null;
  customerAvatar?: string | null;
  actor?: string;
  followReply: number;
  receipts?: { agent?: string | null; customer?: string | null };
  onSeen?: (message: SupportMessage) => void;
  saveFaq?: (message: SupportMessage) => void;
  busy: boolean;
}) {
  const viewport = useRef<HTMLDivElement>(null);
  const atLatest = useRef(true);
  const previousSend = useRef(followReply);
  const [hasUnread, setHasUnread] = useState(false);
  const latest = messages.at(-1)?.id;
  const latestCustomer = [...messages]
    .reverse()
    .find(
      (message) =>
        message.visibility === "PUBLIC" && message.sender_kind === "USER",
    );

  useLayoutEffect(() => {
    const panel = viewport.current;
    if (!panel) return;
    if (atLatest.current || previousSend.current !== followReply) {
      panel.scrollTop = panel.scrollHeight;
      atLatest.current = true;
      setHasUnread(false);
    } else {
      setHasUnread(true);
    }
    previousSend.current = followReply;
  }, [latest, followReply]);

  useLayoutEffect(() => {
    if (atLatest.current && latestCustomer) onSeen?.(latestCustomer);
  }, [latestCustomer, onSeen]);

  return (
    <div className="support-chat-transcript">
      <div
        className="support-chat-scroll"
        role="log"
        aria-label="Conversation messages"
        ref={viewport}
        tabIndex={0}
        onScroll={(event) => {
          const panel = event.currentTarget;
          atLatest.current =
            panel.scrollHeight - panel.clientHeight - panel.scrollTop < 48;
          if (atLatest.current) {
            setHasUnread(false);
            if (latestCustomer) onSeen?.(latestCustomer);
          }
        }}
      >
        <ol className="support-chat-messages">
          {messages.map((message) => {
            const note = message.visibility === "INTERNAL";
            const agent = message.sender_kind === "AGENT";
            const human = agent || message.sender_kind === "USER";
            const name = agent
              ? message.author_id === actor
                ? "You"
                : message.agent_name || "Support agent"
              : message.sender_kind === "USER"
                ? customer || "Customer"
                : message.sender_kind === "ASSISTANT"
                  ? "1More Assistant"
                  : "System";
            const date = message.created_at
              ? new Date(message.created_at)
              : null;
            const [firstName, lastName] = (
              (agent ? message.agent_name : customer) || name
            ).split(/\s+/, 2);
            const avatar = agent ? message.agent_avatar_url : customerAvatar;
            return (
              <li
                key={message.id}
                className={
                  note
                    ? "support-chat-note"
                    : agent
                      ? "support-chat-agent"
                      : undefined
                }
              >
                <div className="support-chat-message">
                  <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                    {note ? (
                      <Badge tone="warning">Private note</Badge>
                    ) : (
                      <span className="support-chat-author">
                        {human && (
                          <Avatar
                            user={{
                              first_name: firstName ?? null,
                              last_name: lastName ?? null,
                              email: "",
                              avatar_url: avatar?.startsWith("https://")
                                ? avatar
                                : null,
                            }}
                          />
                        )}
                        <strong>{name}</strong>
                      </span>
                    )}
                    {date && Number.isFinite(date.getTime()) && (
                      <time
                        dateTime={message.created_at}
                        className="field-hint"
                      >
                        {clock.format(date)}
                      </time>
                    )}
                  </div>
                  <p className="whitespace-pre-wrap break-words">
                    {message.body}
                  </p>
                  {receipts && !note && human && date && (
                    <span className="field-hint">
                      {date.getTime() <=
                      Date.parse(
                        (agent ? receipts.customer : receipts.agent) ?? "",
                      )
                        ? "Read"
                        : "Unread"}
                    </span>
                  )}
                  {saveFaq &&
                    !note &&
                    message.sender_kind === "ASSISTANT" &&
                    message.faq_candidate !== false && (
                      <Button
                        variant="ghost"
                        disabled={busy}
                        onClick={() => saveFaq(message)}
                      >
                        Save as FAQ draft
                      </Button>
                    )}
                </div>
              </li>
            );
          })}
        </ol>
      </div>
      {hasUnread && (
        <div className="support-chat-new">
          <Button
            variant="secondary"
            onClick={() => {
              const panel = viewport.current;
              if (!panel) return;
              panel.scrollTop = panel.scrollHeight;
              atLatest.current = true;
              setHasUnread(false);
            }}
          >
            New messages
          </Button>
        </div>
      )}
    </div>
  );
}
