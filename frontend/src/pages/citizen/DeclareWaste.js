import { useState, useEffect } from "react";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import ui, { Badge } from "../../styles/ui";

export default function DeclareWaste() {
  const [materials, setMaterials] = useState([]);
  const [form, setForm] = useState({ material: "", quantity: "", photo: null });
  const [declarations, setDeclarations] = useState([]);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get("/waste/materials/").then((r) => setMaterials(r.data));
    api.get("/waste/declarations/").then((r) => setDeclarations(r.data));
  }, []);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handlePhoto = (e) => {
    setForm({ ...form, photo: e.target.files[0] });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const formElement = e.currentTarget;
    setError(null);
    setSuccess(false);

    // Use FormData because we may have a file
    const data = new FormData();
    data.append("material", form.material);
    data.append("quantity", form.quantity);
    if (form.photo) data.append("photo", form.photo);

    try {
      const { data: created } = await api.post("/waste/declarations/", data, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDeclarations([created, ...declarations]);
      setForm({ material: "", quantity: "", photo: null });
      formElement.reset(); // also empties the photo field
      setSuccess(true);
    } catch (err) {
      setError(apiError(err, "Failed to submit declaration."));
    }
  };

  return (
    <div style={ui.container}>
      <h2>Declare Waste</h2>
      <form onSubmit={handleSubmit} style={ui.form}>
        <select name="material" value={form.material} onChange={handleChange}
          required style={ui.input}>
          <option value="">Select material…</option>
          {materials.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name} — {m.coins_per_unit} coins/{m.unit}
            </option>
          ))}
        </select>
        <input name="quantity" type="number" min="0.01" step="0.01"
          placeholder="Quantity" value={form.quantity}
          onChange={handleChange} required style={ui.input} />
        <label style={{ display: "flex", flexDirection: "column", ...ui.muted }}>
          Photo (optional)
          <input type="file" accept="image/*" onChange={handlePhoto} style={{ marginTop: 4 }} />
        </label>
        {success && <p style={ui.success}>Declaration submitted! A collector will verify it.</p>}
        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" style={ui.button}>Submit Declaration</button>
      </form>

      <h3>My Declarations</h3>
      {declarations.length === 0 ? (
        <p>No declarations yet.</p>
      ) : (
        <table style={ui.table}>
          <thead>
            <tr>
              <th style={ui.th}>Material</th><th style={ui.th}>Quantity</th><th style={ui.th}>Status</th><th style={ui.th}>Date</th>
            </tr>
          </thead>
          <tbody>
            {declarations.map((d) => (
              <tr key={d.id}>
                <td style={ui.td}>{d.material_name}</td>
                <td style={ui.td}>{d.quantity}</td>
                <td style={ui.td}><Badge status={d.status} /></td>
                <td style={ui.td}>{new Date(d.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
