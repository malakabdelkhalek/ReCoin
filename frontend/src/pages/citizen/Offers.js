import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { showDate } from "../../utils/dates";
import { QRCodeSVG } from "qrcode.react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { Megaphone } from "lucide-react";
import CoinIcon from "../../components/CoinIcon";

export default function Offers() {
  const tr = useTr();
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
    if (!window.confirm(tr("Spend {n} Coins on “{offer}”?", { n: offer.coin_cost, offer: offer.title }))) return;
    setError(null);
    setMessage(null);
    try {
      const { data } = await api.post(`/rewards/offers/${offer.id}/redeem/`);
      setMessage(tr("Done! Your coupon is {code}. Show its QR code (below) at {place}.", { code: data.code, place: data.business_name }));
      load();
    } catch (err) {
      setError(apiError(err, tr("Could not redeem this offer.")));
    }
  };

  return (
    <div style={ui.container}>
      <h2>{tr("Offers")}</h2>
      {banners.map((b) => (
        <div key={b.id} style={styles.promo}><Megaphone size={18} style={{ verticalAlign: "-3px" }} /> <strong>{b.business}</strong>: {b.message}</div>
      ))}
      <p>{tr("You have {n} Coins.", { n: balance.toFixed(0) })}</p>
      {message && <p style={{ ...ui.success, ...styles.banner }}>{message}</p>}
      {error && <p style={ui.error}>{error}</p>}

      {offers.length === 0 ? <p>{tr("No offers available right now.")}</p> : (
        <div style={styles.grid}>
          {offers.map((o) => (
            <div key={o.id} style={ui.card}>
              <div style={ui.muted}>{o.business_name}</div>
              <h3 dir="auto" style={{ margin: "4px 0" }}>{o.title}</h3>
              <p dir="auto">{o.description}</p>
              {o.valid_until && <div style={ui.muted}>{tr("Until {date}", { date: showDate(o.valid_until) })}</div>}
              {o.stock !== null && <div style={ui.muted}>{tr("{n} left", { n: o.stock })}</div>}
              <button style={{ ...ui.button, marginTop: 8, width: "100%", opacity: balance < o.coin_cost ? 0.5 : 1 }}
                disabled={balance < o.coin_cost} onClick={() => redeem(o)}>
                {o.coin_cost} <CoinIcon /> {tr("Redeem")}
              </button>
            </div>
          ))}
        </div>
      )}

      <h3>{tr("My coupons")}</h3>
      {coupons.length === 0 ? <p>{tr("No coupons yet.")}</p> : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>QR</th><th style={ui.th}>{tr("Code")}</th><th style={ui.th}>{tr("Offer")}</th><th style={ui.th}>{tr("Where")}</th><th style={ui.th}>{tr("Status")}</th></tr>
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
  promo: { background: "var(--brass-tint)", border: "1px solid var(--line)", padding: 10, borderRadius: 6, marginBottom: 8 },
};
