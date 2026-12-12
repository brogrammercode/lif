// RFC 4180 quotes, commas, embedded newlines, BOM and CRLF; never execute cells.
export function parseCsvRecords(text: string) {
  const records: { cells: string[]; line: number }[] = [];
  let line = 1,
    recordLine = 1;
  let record: string[] = [],
    value = "",
    quoted = false,
    closed = false;
  const content = text.replace(/^\uFEFF/, "");
  const cell = () => {
    record.push(value.trim());
    value = "";
    closed = false;
  };
  const row = () => {
    cell();
    if (record.some(Boolean)) records.push({ cells: record, line: recordLine });
    record = [];
  };
  for (let i = 0; i < content.length; i++) {
    const char = content[i];
    if (quoted) {
      if (char === '"') {
        if (content[i + 1] === '"') {
          value += '"';
          i++;
        } else {
          quoted = false;
          closed = true;
        }
      } else {
        value += char;
        if (char === "\n" || (char === "\r" && content[i + 1] !== "\n")) line++;
      }
    } else if (char === '"') {
      if (value || closed)
        throw new Error(
          "A quote must begin a quoted cell. Escape quotes as two double quotes.",
        );
      quoted = true;
    } else if (char === ",") cell();
    else if (char === "\n" || char === "\r") {
      if (char === "\r" && content[i + 1] === "\n") i++;
      row();
      line++;
      recordLine = line;
    } else {
      if (closed && char?.trim())
        throw new Error("Put a comma or newline after a closing quote.");
      if (!closed) value += char;
    }
  }
  if (quoted) throw new Error("A quoted cell was not closed.");
  row();
  return records;
}
