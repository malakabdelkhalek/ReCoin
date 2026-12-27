import { useState } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import AuthLayout from "../../components/AuthLayout";
import ui from "../../styles/ui";
import { useLanguage } from "../../i18n/LanguageContext";

const ROLES = ["citizen", "business", "collector", "factory"];

export default function Register() {
  const navigate = useNavigate();
  const t = useLanguage().t.auth;
  const nav = useLanguage().t.nav;
  const [params] = useSearchParams(); // the landing page links here with ?role=…
  const wanted = params.get("role");
  const [form, setForm] = useState({
    username: "", email: "", password: "", role: ROLES.includes(wanted) ? wanted : "citizen", phone: "", address: "",
  });
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await api.post("/users/register/", form);
      navigate("/login", {
        state: { created: true },
      });
    } catch (err) {
      setError(apiError(err, t.registerFailed));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout picture="register" message={t.registerSide}>
      <h2>{t.registerTitle}</h2>
      <form onSubmit={handleSubmit}>
        <input name="username" placeholder={t.username} aria-label={t.username} value={form.username}
          onChange={handleChange} required style={ui.input} />
        <input name="email" type="email" placeholder={t.email} aria-label={t.email} value={form.email}
          onChange={handleChange} required style={ui.input} />
        <input name="password" type="password" placeholder={t.password} aria-label={t.password} value={form.password}
          onChange={handleChange} required style={ui.input} />
        <select name="role" aria-label={t.type} value={form.role} onChange={handleChange} style={ui.input}>
          {ROLES.map((r) => (
            <option key={r} value={r}>{t[r]}</option>
          ))}
        </select>
        <input name="phone" placeholder={t.phone} aria-label={t.phone} value={form.phone}
          onChange={handleChange} style={ui.input} />
        <input name="address" placeholder={t.address} aria-label={t.address} value={form.address}
          onChange={handleChange} style={ui.input} />

        {/* Non-citizen accounts need admin approval — let the user know */}
        {form.role !== "citizen" && (
          <p style={{ ...ui.muted, background: "var(--glass-tint)", padding: 12, borderRadius: 8, margin: 0 }}>
            {t.approval}
          </p>
        )}

        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" disabled={loading} style={{ ...ui.button, background: "var(--shutter)" }}>
          {loading ? t.registerBusy : nav.register}
        </button>
      </form>
      <p>{t.hasAccount} <Link to="/login">{nav.login}</Link></p>
    </AuthLayout>
  );
}
