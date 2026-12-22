import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { showDateTime } from "../../utils/dates";
import { QRCodeSVG } from "qrcode.react";
import api from "../../api/axios";
import ui from "../../styles/ui";
import CoinIcon from "../../components/CoinIcon";

export default function Wallet() {
  const tr = useTr();
  const [wallet, setWallet] = useState(null);
  const [error, setError] = useState(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api.get("/rewards/wallet/")
      .then((r) => setWallet(r.data))
      .catch(() => setError("Could not load your wallet."));
  }, []);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(wallet.qr_code);
      setCopied(true);
    } catch {
      window.prompt(tr("Copy your code:"), wallet.qr_code); // the browser refused: let the user copy it by hand
    }
  };

  if (error) return <div style={ui.container}><p style={ui.error}>{tr(error)}</p></div>;
  if (!wallet) return <div style={ui.container}><p>{tr("Loading…")}</p></div>;

  return (
    <div style={ui.container}>
      <h2>{tr("My Coins")}</h2>
      <div style={styles.top}>
        <div style={{ ...ui.card, ...styles.balance }}>
          <div className="wallet-coin"><CoinIcon size={92} /></div>
          <div style={ui.muted}>{tr("Balance")}</div>
          <div style={styles.amount}>{Number(wallet.balance).toFixed(0)}</div>
          <div style={ui.muted}>{tr("Exchange them in Offers")}</div>
        </div>
        <div style={{ ...ui.card, textAlign: "center" }}>
          <div style={ui.muted}>{tr("Show this QR code to the collector")}</div>
          <div id="my-qr" style={{ padding: 12, background: "white" }}>
            <QRCodeSVG value={wallet.qr_code} size={180} level="M" />
          </div>
          <button onClick={copy} style={ui.smallButton}>{copied ? tr("Copied ✓") : tr("Copy code")}</button>
        </div>
      </div>

      <h3>{tr("History")}</h3>
      {wallet.transactions.length === 0 ? (
        <p>{tr("No transactions yet. Declare waste and get it collected to earn Coins.")}</p>
      ) : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>{tr("Date")}</th><th style={ui.th}>{tr("Description")}</th><th style={ui.th}>{tr("Coins")}</th></tr>
          </thead>
          <tbody>
            {wallet.transactions.map((t) => (
              <tr key={t.id}>
                <td style={ui.td}>{showDateTime(t.created_at)}</td>
                <td style={ui.td}>{tr.server(t.description)}</td>
                <td style={{ ...ui.td, fontWeight: "bold", color: t.amount >= 0 ? "var(--ok)" : "var(--danger)" }}>
                  <bdi dir="ltr">{t.amount >= 0 ? "+" : ""}{Number(t.amount).toFixed(2)}</bdi>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const styles = {
  top: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 16 },
  balance: { display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 8 },
  amount: { fontSize: "3.6rem", fontWeight: 800, lineHeight: 1, fontVariantNumeric: "tabular-nums" },
};
