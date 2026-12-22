import { currentTranslator } from "../i18n/translate";

// Turn a Django REST Framework error response into one readable sentence, in the language of the page.
export function apiError(err, fallback) {
  const tr = currentTranslator();
  const other = fallback || tr("Something went wrong.");
  const data = err?.response?.data;
  if (!data) return other;
  if (typeof data === "string") return other;
  if (data.detail) return tr.server(data.detail);
  const parts = Object.entries(data).map(([field, msg]) => {
    const text = Array.isArray(msg) ? msg.map((m) => (typeof m === "object" ? JSON.stringify(m) : tr.server(m))).join(" ") : tr.server(String(msg));
    return field === "non_field_errors" ? text : `${tr.field(field)}: ${text}`;
  });
  return parts.join(" · ") || other;
}
