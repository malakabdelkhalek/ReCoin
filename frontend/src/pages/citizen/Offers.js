import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { Megaphone } from "lucide-react";
import CoinIcon from "../../components/CoinIcon";

export default function Offers() {
  const [offers, setOffers] = useState([]);
  const [coupons, setCoupons] = useState([]);
  const [balance, setBalance] = useState(0);
  const [banners, setBanners] = useState([]);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    api.get("/rewards/offers/").then((r) => setOffers(r.data));
    api.get("/rewards/coupons/").then((r) => setCoupons(r.data));
    api.get("/rewards/wallet/").then((r) => setBalance(Number(r.data.balance)));
    api.get("/business/banners/").then((r) => setBanners(r.data)).catch(() => {});
  };
  useEffect(load, []);

  const redeem = async (offer) => {
    if (!window.confirm(`Spend ${offer.coin_cost} Coins on “${offer.title}”?`)) return;
    setError(null);
    setMessage(null);
    try {
      const { data } = await api.post(`/rewards/offers/${offer.id}/redeem/`);
      setMessage(`Done! Your coupon is ${data.code}. Show its QR code (below) at ${data.business_name}.`);
      load();
    } catch (err) {
      setError(apiError(err, "Could not redeem this offer."));
    }
  };

  return (
    <div style={ui.container}>
      <h2>Offers</h2>
      {banners.map((b) => (
        <div key={b.id} style={styles.promo}><Megaphone size={18} style={{ verticalAlign: "-3px" }} /> <strong>{b.business}</strong>: {b.message}</div>
      ))}
      <p>You have <strong>{balance.toFixed(0)} Coins</strong>.</p>
      {message && <p style={{ ...ui.success, ...styles.banner }}>{message}</p>}
      {error && <p style={ui.error}>{error}</p>}

      {offers.length === 0 ? <p>No offers available right now.</p> : (
        <div style={styles.grid}>
          {offers.map((o) => (
            <div key={o.id} style={ui.card}>
              <div style={ui.muted}>{o.business_name}</div>
              <h3 style={{ margin: "4px 0" }}>{o.title}</h3>
              <p>{o.description}</p>
              {o.valid_until && <div style={ui.muted}>Until {new Date(o.valid_until).toLocaleDateString()}</div>}
              {o.stock !== null && <div style={ui.muted}>{o.stock} left</div>}
              <button style={{ ...ui.button, marginTop: 8, width: "100%", opacity: balance < o.coin_cost ? 0.5 : 1 }}
                disabled={balance < o.coin_cost} onClick={() => redeem(o)}>
                {o.coin_cost} <CoinIcon /> Redeem
              </button>
            </div>
          ))}
        </div>
      )}

      <h3>My coupons</h3>
      {coupons.length === 0 ? <p>No coupons yet.</p> : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>QR</th><th style={ui.th}>Code</th><th style={ui.th}>Offer</th><th style={ui.th}>Where</th><th style={ui.th}>Status</th></tr>
          </thead>
          <tbody>
            {coupons.map((c) => (
              <tr key={c.id}>
                <td style={ui.td}>
                  {c.status === "active" ? <QRCodeSVG value={c.code} size={64} /> : "—"}
                </td>
                <td style={{ ...ui.td, fontFamily: "monospace", fontWeight: "bold" }}>{c.code}</td>
                <td style={ui.td}>{c.offer_title}</td>
                <td style={ui.td}>{c.business_name}</td>
                <td style={ui.td}><Badge status={c.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const styles = {
  grid: { display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 12 },
  banner: { background: "var(--glass-tint)", padding: 12, borderRadius: 6 },
  promo: { background: "var(--brass-tint)", border: "1px solid var(--brass)", padding: 10, borderRadius: 6, marginBottom: 8 },
};
