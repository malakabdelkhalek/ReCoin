import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import api from "../../api/axios";
import ui from "../../styles/ui";
import { apiError } from "../../utils/errors";
import QRScanner from "../../components/QRScanner";

export default function ValidateCollection() {
  const [params] = useSearchParams();
  const [mode, setMode] = useState("camera"); // camera | manual
  const [manualCode, setManualCode] = useState("");
  const [qrCode, setQrCode] = useState(null);
  const [scan, setScan] = useState(null);          // result of /pickups/scan/
  const [quantities, setQuantities] = useState({}); // declaration id -> verified quantity
  const [included, setIncluded] = useState({});     // declaration id -> checked
  const [pickup, setPickup] = useState(params.get("pickup") || "");
  const [dropoff, setDropoff] = useState("");
  const [points, setPoints] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get("/locations/dropoff-points/").then((r) => setPoints(r.data)).catch(() => {});
  }, []);

  const lookup = async (code) => {
    setError(null);
    try {
      const { data } = await api.post("/pickups/scan/", { qr_code: code });
      setQrCode(code);
      setScan(data);
      const q = {}, inc = {};
      const pickupDecls = data.pickups.find((p) => String(p.id) === String(pickup))
        ?.declaration_details.map((d) => d.id);
      data.declarations.forEach((d) => {
        q[d.id] = d.quantity;
        inc[d.id] = pickupDecls ? pickupDecls.includes(d.id) : true;
      });
      setQuantities(q);
      setIncluded(inc);
      if (!data.pickups.some((p) => String(p.id) === String(pickup))) setPickup("");
    } catch (err) {
      setError(apiError(err, "QR code not recognised."));
    }
  };

  const total = scan
    ? scan.declarations.filter((d) => included[d.id])
        .reduce((s, d) => s + (Number(quantities[d.id]) || 0) * Number(d.coins_per_unit), 0)
    : 0;

  const confirm = async () => {
    setError(null);
    const items = scan.declarations.filter((d) => included[d.id])
      .map((d) => ({ declaration: d.id, verified_quantity: quantities[d.id] || 0 }));
    try {
      const { data } = await api.post("/pickups/collections/", {
        qr_code: qrCode, items,
        pickup: pickup || null,
        dropoff_point: dropoff || null,
      });
      setResult(data);
    } catch (err) {
      setError(apiError(err, "Validation failed."));
    }
  };

  const reset = () => {
    setScan(null); setQrCode(null); setResult(null); setManualCode(""); setError(null);
  };

  if (result) {
    return (
      <div style={ui.container}>
        <h2>✅ Collection validated</h2>
        <p><strong>{result.citizen_name}</strong> received <strong>{Number(result.total_coins).toFixed(2)} Coins</strong>.</p>
        <ul>
          {result.items.map((i) => (
            <li key={i.declaration}>{i.material_name}: {i.verified_quantity} {i.unit} → +{i.coins}</li>
          ))}
        </ul>
        <div style={ui.row}>
          <button style={ui.button} onClick={reset}>Scan next citizen</button>
          <Link to="/collector/pickups" style={{ ...ui.button, textDecoration: "none" }}>Back to pickups</Link>
        </div>
      </div>
    );
  }

  return (
    <div style={ui.container}>
      <h2>Scan & validate a collection</h2>
      {error && <p style={ui.error}>{error}</p>}

      {!scan && (
        <>
          <div style={{ ...ui.row, marginBottom: 12 }}>
            <button style={mode === "camera" ? ui.smallButton : ui.ghostButton} onClick={() => setMode("camera")}>📷 Camera</button>
            <button style={mode === "manual" ? ui.smallButton : ui.ghostButton} onClick={() => setMode("manual")}>⌨️ Paste code</button>
          </div>
          {mode === "camera" ? (
            <QRScanner onScan={lookup} />
          ) : (
            <form style={ui.form} onSubmit={(e) => { e.preventDefault(); lookup(manualCode); }}>
              <input style={ui.input} placeholder="RECOIN:…" value={manualCode}
                onChange={(e) => setManualCode(e.target.value)} required />
              <button style={ui.button} type="submit">Look up citizen</button>
            </form>
          )}
        </>
      )}

      {scan && (
        <div>
          <div style={ui.card}>
            Citizen: <strong>{scan.citizen.username}</strong>{scan.citizen.phone && ` · ☎ ${scan.citizen.phone}`}
          </div>

          <div style={{ ...ui.row, marginBottom: 12 }}>
            <label>Pickup&nbsp;
              <select style={ui.input} value={pickup} onChange={(e) => setPickup(e.target.value)}>
                <option value="">— none (drop-off) —</option>
                {scan.pickups.map((p) => <option key={p.id} value={p.id}>#{p.id} · {p.address}</option>)}
              </select>
            </label>
            {!pickup && (
              <label>Drop-off point&nbsp;
                <select style={ui.input} value={dropoff} onChange={(e) => setDropoff(e.target.value)}>
                  <option value="">—</option>
                  {points.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
            )}
          </div>

          {scan.declarations.length === 0 ? (
            <p>This citizen has no pending declarations.</p>
          ) : (
            <>
              <p style={ui.muted}>Weigh or count each item and correct the quantity. Put 0 to reject a declaration.</p>
              <table style={ui.table}>
                <thead>
                  <tr>
                    <th style={ui.th}></th><th style={ui.th}>Material</th><th style={ui.th}>Declared</th>
                    <th style={ui.th}>Verified</th><th style={ui.th}>Coins</th>
                  </tr>
                </thead>
                <tbody>
                  {scan.declarations.map((d) => (
                    <tr key={d.id} style={{ opacity: included[d.id] ? 1 : 0.4 }}>
                      <td style={ui.td}>
                        <input type="checkbox" checked={!!included[d.id]}
                          onChange={(e) => setIncluded({ ...included, [d.id]: e.target.checked })} />
                      </td>
                      <td style={ui.td}>{d.material_name}</td>
                      <td style={ui.td}>{d.quantity} {d.unit}</td>
                      <td style={ui.td}>
                        <input type="number" min="0" step="0.01" style={{ ...ui.input, width: 90 }}
                          value={quantities[d.id]} disabled={!included[d.id]}
                          onChange={(e) => setQuantities({ ...quantities, [d.id]: e.target.value })} />
                      </td>
                      <td style={ui.td}>
                        {included[d.id] ? ((Number(quantities[d.id]) || 0) * Number(d.coins_per_unit)).toFixed(2) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <h3>Total: {total.toFixed(2)} Coins</h3>
              <div style={ui.row}>
                <button style={ui.button} onClick={confirm}
                  disabled={!Object.values(included).some(Boolean)}>Confirm collection</button>
                <button style={ui.ghostButton} onClick={reset}>Cancel</button>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
