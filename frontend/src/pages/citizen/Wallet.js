import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import api from "../../api/axios";
import ui from "../../styles/ui";
import CoinIcon from "../../components/CoinIcon";

export default function Wallet() {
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
      window.prompt("Copy your code:", wallet.qr_code); // the browser refused: let the user copy it by hand
    }
  };

  if (error) return <div style={ui.container}><p style={ui.error}>{error}</p></div>;
  if (!wallet) return <div style={ui.container}><p>Loading…</p></div>;

  return (
    <div style={ui.container}>
      <h2>My Coins</h2>
      <div style={styles.top}>
        <div style={{ ...ui.card, ...styles.balance }}>
          <div className="wallet-coin"><CoinIcon size={92} /></div>
          <div style={ui.muted}>Balance</div>
          <div style={styles.amount}>{Number(wallet.balance).toFixed(0)}</div>
          <div style={ui.muted}>Exchange them in Offers</div>
        </div>
        <div style={{ ...ui.card, textAlign: "center" }}>
          <div style={ui.muted}>Show this QR code to the collector</div>
          <div id="my-qr" style={{ padding: 12, background: "white" }}>
            <QRCodeSVG value={wallet.qr_code} size={180} level="M" />
          </div>
          <button onClick={copy} style={ui.smallButton}>{copied ? "Copied ✓" : "Copy code"}</button>
        </div>
      </div>

      <h3>History</h3>
      {wallet.transactions.length === 0 ? (
        <p>No transactions yet. Declare waste and get it collected to earn Coins.</p>
      ) : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>Date</th><th style={ui.th}>Description</th><th style={ui.th}>Coins</th></tr>
          </thead>
          <tbody>
            {wallet.transactions.map((t) => (
              <tr key={t.id}>
                <td style={ui.td}>{new Date(t.created_at).toLocaleString()}</td>
                <td style={ui.td}>{t.description}</td>
                <td style={{ ...ui.td, fontWeight: "bold", color: t.amount >= 0 ? "var(--glass)" : "var(--danger)" }}>
                  {t.amount >= 0 ? "+" : ""}{Number(t.amount).toFixed(2)}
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
