import { useState } from "react";
import { Copy } from "lucide-react";

export function DigipinValue({
  code,
  copyable = false,
}: {
  code: string;
  copyable?: boolean;
}) {
  const [message, setMessage] = useState("");
  return (
    <span className="inline-flex min-w-0 flex-wrap items-center gap-x-1.5 gap-y-1 text-xs text-ink">
      <img src="/digipin.png" alt="DIGIPIN" className="h-3 w-auto shrink-0" />
      <code className="select-all tracking-wide">{code}</code>
      {copyable && (
        <>
          <button
            type="button"
            className="icon-button size-7! min-w-0 hover:bg-canvas"
            aria-label="Copy DIGIPIN"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(code);
                setMessage("Copied");
              } catch {
                setMessage("Select the code to copy");
              }
            }}
          >
            <Copy size={14} aria-hidden="true" />
          </button>
          <span aria-live="polite" className="text-muted">
            {message}
          </span>
        </>
      )}
    </span>
  );
}
