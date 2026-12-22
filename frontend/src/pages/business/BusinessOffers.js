import { useEffect, useState } from "react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import CoinIcon from "../../components/CoinIcon";

const EMPTY = { title: "", description: "", coin_cost: "", stock: "", valid_until: "" };

export default function BusinessOffers() {
  const [offers, setOffers] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => api.get("/rewards/business/offers/").then((r) => setOffers(r.data));
  useEffect(() => { load(); }, []);

  const set = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await api.post("/rewards/business/offers/", {
        ...form,
        stock: form.stock === "" ? null : form.stock,
        valid_until: form.valid_until || null,
      });
      setForm(EMPTY);
      setMessage("Offer published — citizens have been notified.");
      load();
    } catch (err) {
      setError(apiError(err, "Could not create the offer."));
    }
  };

  const toggle = async (o) => {
    setError(null);
    try {
      await api.patch(`/rewards/business/offers/${o.id}/`, { is_active: !o.is_active });
      load();
    } catch (err) {
      setError(apiError(err));
    }
  };

  return (
    <div style={ui.container}>
      <h2>My offers</h2>
      <p style={ui.muted}>Give citizens a discount or a gift in exchange for their Coins — it brings you new customers.</p>
      <form onSubmit={submit} style={ui.form}>
        <input name="title" style={ui.input} placeholder="Title (e.g. Free coffee)" required value={form.title} onChange={set} />
        <textarea name="description" style={ui.input} placeholder="Description" rows={2} value={form.description} onChange={set} />
        <div style={ui.row}>
          <input name="coin_cost" type="number" min="1" style={ui.input} placeholder="Cost in Coins" required value={form.coin_cost} onChange={set} />
          <input name="stock" type="number" min="0" style={ui.input} placeholder="Stock (empty = unlimited)" value={form.stock} onChange={set} />
          <label style={ui.muted}>Valid until&nbsp;
            <input name="valid_until" type="date" style={ui.input} value={form.valid_until} onChange={set} />
          </label>
        </div>
        {error && <p style={ui.error}>{error}</p>}
        {message && <p style={ui.success}>{message}</p>}
        <button type="submit" style={ui.button}>Publish offer</button>
      </form>

      {offers.length === 0 ? <p>No offers yet.</p> : (
        <table style={ui.table}>
          <thead>
            <tr>
              <th style={ui.th}>Offer</th><th style={ui.th}>Cost</th><th style={ui.th}>Stock</th>
              <th style={ui.th}>Redeemed</th><th style={ui.th}>Status</th><th style={ui.th}></th>
            </tr>
          </thead>
          <tbody>
            {offers.map((o) => (
              <tr key={o.id}>
                <td style={ui.td}><strong>{o.title}</strong><div style={ui.muted}>{o.description}</div></td>
                <td style={ui.td}>{o.coin_cost} <CoinIcon /></td>
                <td style={ui.td}>{o.stock ?? "∞"}</td>
                <td style={ui.td}>{o.redeemed_count}</td>
                <td style={ui.td}><Badge status={o.is_active ? "active" : "cancelled"} /></td>
                <td style={ui.td}>
                  <button style={o.is_active ? ui.ghostButton : ui.smallButton} onClick={() => toggle(o)}>
                    {o.is_active ? "Deactivate" : "Activate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
