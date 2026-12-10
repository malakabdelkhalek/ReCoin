import { useEffect, useState } from "react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import QRScanner from "../../components/QRScanner";

export default function BusinessCoupons() {
  const [code, setCode] = useState("");
  const [scanning, setScanning] = useState(false);
  const [found, setFound] = useState(null);
  const [coupons, setCoupons] = useState([]);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => api.get("/rewards/business/coupons/").then((r) => setCoupons(r.data));
  useEffect(() => { load(); }, []);

  // Look up a coupon by code (typed in the form, or read from the citizen's QR code)
  const check = async (value) => {
    setError(null); setMessage(null); setFound(null);
    try {
      const { data } = await api.get("/rewards/business/coupons/lookup/", { params: { code: value } });
      setFound(data);
    } catch (err) {
      setError(apiError(err, "Coupon not found."));
    }
  };

  const lookup = (e) => {
    e.preventDefault();
    check(code);
  };

  const onScan = (text) => {
    setScanning(false);
    setCode(text);
    check(text);
  };

  const use = async () => {
    setError(null);
    try {
      const { data } = await api.post("/rewards/business/coupons/use/", { code: found.code });
      setMessage(`Coupon ${data.code} accepted ✓ — give ${data.citizen_name} their “${data.offer_title}”.`);
      setFound(null);
      setCode("");
      load();
    } catch (err) {
      setError(apiError(err));
    }
  };

  return (
    <div style={ui.container}>
      <h2>Validate a coupon</h2>
      <form onSubmit={lookup} style={{ ...ui.row, marginBottom: 16 }}>
        <input style={{ ...ui.input, flex: 1, textTransform: "uppercase", fontFamily: "monospace" }}
          placeholder="RC-XXXX-XXXX" value={code} onChange={(e) => setCode(e.target.value)} required />
        <button style={ui.button} type="submit">Check</button>
        <button style={scanning ? ui.ghostButton : ui.smallButton} type="button"
          onClick={() => setScanning(!scanning)}>{scanning ? "Close camera" : "📷 Scan QR"}</button>
      </form>
      {scanning && <QRScanner onScan={onScan} />}
      {error && <p style={ui.error}>{error}</p>}
      {message && <p style={ui.success}>{message}</p>}
      {found && (
        <div style={ui.card}>
          <div><strong>{found.offer_title}</strong> — {found.citizen_name}</div>
          <div style={{ margin: "8px 0" }}><Badge status={found.status} /></div>
          {found.status === "active"
            ? <button style={ui.button} onClick={use}>Mark as used</button>
            : <p style={ui.error}>Already used on {new Date(found.used_at).toLocaleString()}.</p>}
        </div>
      )}

      <h3>Redeemed coupons</h3>
      {coupons.length === 0 ? <p>No coupons yet.</p> : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>Code</th><th style={ui.th}>Offer</th><th style={ui.th}>Citizen</th><th style={ui.th}>Date</th><th style={ui.th}>Status</th></tr>
          </thead>
          <tbody>
            {coupons.map((c) => (
              <tr key={c.id}>
                <td style={{ ...ui.td, fontFamily: "monospace" }}>{c.code}</td>
                <td style={ui.td}>{c.offer_title}</td>
                <td style={ui.td}>{c.citizen_name}</td>
                <td style={ui.td}>{new Date(c.created_at).toLocaleDateString()}</td>
                <td style={ui.td}><Badge status={c.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
