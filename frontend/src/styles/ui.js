// Shared inline styles so every Sprint 2 page looks the same as Sprint 1.
export const GREEN = "#2e7d32";

const ui = {
  container: { maxWidth: 760, margin: "40px auto", padding: "0 16px" },
  form: { display: "flex", flexDirection: "column", gap: 12, marginBottom: 32 },
  row: { display: "flex", gap: 12, flexWrap: "wrap" },
  input: { padding: "10px", fontSize: "1rem", borderRadius: 4, border: "1px solid #ccc" },
  button: { padding: "10px 16px", backgroundColor: GREEN, color: "white", border: "none", borderRadius: 4, cursor: "pointer", fontSize: "1rem" },
  smallButton: { padding: "6px 12px", backgroundColor: GREEN, color: "white", border: "none", borderRadius: 4, cursor: "pointer" },
  ghostButton: { padding: "6px 12px", background: "white", color: "#b71c1c", border: "1px solid #b71c1c", borderRadius: 4, cursor: "pointer" },
  card: { border: "1px solid #e0e0e0", borderRadius: 8, padding: 16, marginBottom: 12, background: "white" },
  table: { width: "100%", borderCollapse: "collapse" },
  th: { textAlign: "left", borderBottom: "2px solid #e0e0e0", padding: "8px 4px" },
  td: { borderBottom: "1px solid #eee", padding: "8px 4px" },
  error: { color: "#c62828" },
  success: { color: GREEN },
  muted: { color: "#777", fontSize: "0.9rem" },
};

export const STATUS_COLORS = {
  pending: "#f9a825", accepted: "#1565c0", completed: GREEN, verified: GREEN,
  cancelled: "#757575", rejected: "#c62828", active: GREEN, used: "#757575",
  available: GREEN, ordered: "#1565c0", delivered: "#6a1b9a", placed: "#1565c0",
  regular: "#00796b", bulky: "#ef6c00",
};

// Sprint 3: green label (Bronze, Silver, Gold)
const LABEL_COLORS = { bronze: "#a0522d", silver: "#78909c", gold: "#c9a227" };

export function GreenLabel({ level }) {
  if (!level) return <span style={{ color: "#777", fontSize: "0.85rem" }}>No label yet</span>;
  return (
    <span style={{
      background: LABEL_COLORS[level], color: "white", borderRadius: 12, padding: "2px 10px",
      fontSize: "0.8rem", fontWeight: "bold", textTransform: "capitalize",
    }}>🌿 {level}</span>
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

export function Badge({ status }) {
  return (
    <span style={{
      background: STATUS_COLORS[status] || "#999", color: "white", borderRadius: 12,
      padding: "2px 10px", fontSize: "0.8rem", textTransform: "capitalize",
    }}>{status}</span>
  );
}

export default ui;
