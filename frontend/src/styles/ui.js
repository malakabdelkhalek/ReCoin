import { Leaf } from "lucide-react";
import { useTr } from "../i18n/LanguageContext";

// Shared styles of every page inside the app. The colours are defined in index.css.
export const GREEN = "var(--ok)";

const ui = {
  container: { maxWidth: 960, margin: "0 auto", padding: "40px 20px 72px" },
  form: { display: "flex", flexDirection: "column", gap: 14, marginBottom: 32, padding: 20, background: "var(--sheet)", border: "1px solid var(--line)", borderRadius: 14 },
  row: { display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" },
  input: { padding: "11px 12px", fontSize: "1rem", borderRadius: 8, border: "1px solid #8fa19b" },
  button: { padding: "12px 20px", backgroundColor: "var(--glass)", color: "white", border: "none", borderRadius: 10, cursor: "pointer", fontSize: "1rem", fontWeight: 650 },
  smallButton: { padding: "9px 15px", backgroundColor: "var(--glass)", color: "white", border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 600 },
  ghostButton: { padding: "9px 15px", background: "var(--sheet)", color: "var(--danger)", border: "1px solid currentColor", borderRadius: 8, cursor: "pointer", fontWeight: 600 },
  card: { border: "1px solid var(--line)", borderRadius: 14, padding: 18, marginBottom: 12, background: "var(--sheet)" },
  table: { width: "100%", borderCollapse: "collapse", background: "var(--sheet)", borderRadius: 14, overflow: "hidden" },
  th: { textAlign: "start", borderBottom: "1px solid var(--line)", padding: "12px 14px", color: "var(--ink-soft)", fontWeight: 600 },
  td: { borderBottom: "1px solid var(--line)", padding: "12px 14px", verticalAlign: "top" },
  error: { color: "var(--danger)", fontWeight: 600 },
  success: { color: GREEN, fontWeight: 600 },
  muted: { color: "var(--ink-soft)", fontSize: "0.95rem" },
};

export const STATUS_COLORS = {
  pending: "#8a5a00", accepted: "var(--pet)", completed: GREEN, verified: GREEN,
  cancelled: "#5f6d68", rejected: "var(--danger)", active: GREEN, used: "#5f6d68",
  available: GREEN, ordered: "var(--pet)", delivered: "#6a3a8c", placed: "var(--pet)",
  regular: "#1d6a72", bulky: "#a3470b",
};

// Sprint 3: green label (Bronze, Silver, Gold)
const LABEL_COLORS = { bronze: "#96502c", silver: "#5c6f78", gold: "#8a6400" };

export function GreenLabel({ level }) {
  const tr = useTr();
  if (!level) return <span style={{ color: "var(--ink-soft)", fontSize: "0.9rem" }}>{tr("No label yet")}</span>;
  return (
    <span style={{
      background: LABEL_COLORS[level], color: "white", borderRadius: 6, padding: "3px 9px",
      fontSize: "0.8rem", fontWeight: "bold", textTransform: "capitalize",
    }}><Leaf size={14} style={{ verticalAlign: "-2px" }} /> {tr(level)}</span>
  );
}

export const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

// Ask the browser for the current position: resolves to {latitude, longitude}.
export function currentPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error("Geolocation is not available."));
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ latitude: Number(p.coords.latitude.toFixed(6)), longitude: Number(p.coords.longitude.toFixed(6)) }),
      () => reject(new Error("Could not get your position.")),
    );
  });
}

export function Badge({ status, label }) {
  const tr = useTr();
  return (
    <span style={{
      background: STATUS_COLORS[status] || "#5f6d68", color: "white", borderRadius: 6,
      padding: "3px 9px", fontSize: "0.8rem", textTransform: "capitalize",
    }}>{label || tr(status)}</span>
  );
}

export default ui;
