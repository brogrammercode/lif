import { useRef, useState } from "react";
import { Button } from "./Button";
import { Icon } from "./Icon";

export function FileUpload({
  id,
  label,
  file = null,
  onSelect,
  onSelectFiles,
  onRemove,
  disabled = false,
  compact = false,
  accept = ".pdf,application/pdf",
  fileLabel = "PDF",
  limit = "PDF only · Up to 3 MB",
  hint = "Preview only. The PDF uploads when you confirm approval.",
  selectedStatus = "Ready for approval",
}: {
  id: string;
  label: string;
  file?: File | null;
  onSelect?: (file: File) => void;
  onSelectFiles?: (files: File[]) => void;
  onRemove?: () => void;
  disabled?: boolean;
  compact?: boolean;
  accept?: string;
  fileLabel?: string;
  limit?: string;
  hint?: string;
  selectedStatus?: string;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const plural = Boolean(onSelectFiles);
  const subject = plural ? fileLabel.toLowerCase() : `a ${fileLabel}`;
  function select(files: FileList | null) {
    if (!files?.length || disabled) return;
    if (onSelectFiles) onSelectFiles(Array.from(files));
    else onSelect?.(files[0]!);
  }
  return (
    <div className="field-group image-field">
      <label htmlFor={id}>{label}</label>
      <input
        ref={input}
        id={id}
        className="sr-only"
        type="file"
        tabIndex={-1}
        accept={accept}
        multiple={plural}
        disabled={disabled}
        aria-describedby={id + "-hint"}
        onChange={(event) => {
          select(event.target.files);
          event.target.value = "";
        }}
      />
      <button
        type="button"
        className={`image-dropzone${compact ? " image-dropzone-compact" : ""}${dragging ? " is-dragging" : ""}`}
        disabled={disabled}
        aria-label={(file ? "Replace " : "Choose ") + label.toLowerCase()}
        aria-describedby={id + "-hint"}
        onClick={() => input.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) {
            event.dataTransfer.dropEffect = "copy";
            setDragging(true);
          }
        }}
        onDragLeave={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null))
            setDragging(false);
        }}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          select(event.dataTransfer.files);
        }}
      >
        <span className="image-upload-preview">
          <Icon name={file ? "check" : "upload"} size={28} />
        </span>
        <span className="image-upload-copy">
          <strong>
            {dragging
              ? `Drop your ${fileLabel} here`
              : file
                ? file.name
                : `Drag and drop ${subject} here`}
          </strong>
          <span>
            {file
              ? (file.size / 1024 / 1024).toFixed(2) + " MB"
              : "or click to browse your files"}
          </span>
          <span className="image-upload-status">
            {file ? selectedStatus : limit}
          </span>
        </span>
      </button>
      <div className="image-upload-actions">
        <p id={id + "-hint"} className="field-hint">
          {hint}
        </p>
        {file && (
          <Button variant="ghost" disabled={disabled} onClick={onRemove}>
            Remove {fileLabel}
          </Button>
        )}
      </div>
    </div>
  );
}
