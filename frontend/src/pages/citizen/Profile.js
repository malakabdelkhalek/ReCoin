import { useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { useAuth } from "../../context/AuthContext";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import ui from "../../styles/ui";

export default function Profile() {
  const tr = useTr();
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({ phone: user.phone, address: user.address, show_in_rankings: Boolean(user.show_in_rankings) });
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSaved(false);
    try {
      const { data } = await api.patch("/users/profile/", form);
      updateUser(data);
      setSaved(true);
    } catch (err) {
      setError(apiError(err, tr("Failed to update profile.")));
    }
  };

  return (
    <div style={ui.container}>
      <h2>{tr("My Profile")}</h2>
      <p><strong>{tr("Username")}:</strong> {user.username}</p>
      <p><strong>{tr("Email")}:</strong> {user.email}</p>
      <p><strong>{tr("Role")}:</strong> {tr(user.role)}</p>
      <p><strong>{tr("Status")}:</strong> {user.is_approved ? tr("Approved") : tr("Pending approval")}</p>

      <h3>{tr("Edit Profile")}</h3>
      <form onSubmit={handleSubmit} style={ui.form}>
        <input name="phone" placeholder={tr("Phone")} value={form.phone}
          onChange={handleChange} style={ui.input} />
        <input name="address" placeholder={tr("Address")} value={form.address}
          onChange={handleChange} style={ui.input} />
        {["citizen", "collector"].includes(user.role) && (
          <label><input type="checkbox" name="show_in_rankings" checked={form.show_in_rankings} onChange={handleChange} /> {tr("Show my username in the rankings and the Green Awards")}</label>
        )}
        {saved && <p style={ui.success}>{tr("Profile updated.")}</p>}
        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" style={ui.button}>{tr("Save changes")}</button>
      </form>
    </div>
  );
}
