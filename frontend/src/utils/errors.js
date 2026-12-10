// Turn a Django REST Framework error response into one readable sentence.
export function apiError(err, fallback = "Something went wrong.") {
  const data = err?.response?.data;
  if (!data) return fallback;
  if (typeof data === "string") return fallback;
  if (data.detail) return data.detail;
  const parts = Object.entries(data).map(([field, msg]) => {
    const text = Array.isArray(msg) ? msg.map((m) => (typeof m === "object" ? JSON.stringify(m) : m)).join(" ") : String(msg);
    return field === "non_field_errors" ? text : `${field}: ${text}`;
  });
  return parts.join(" · ") || fallback;
}
