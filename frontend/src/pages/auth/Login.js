import { useState } from "react";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { homeFor } from "../../utils/home";
import AuthLayout from "../../components/AuthLayout";
import ui from "../../styles/ui";
import { useLanguage } from "../../i18n/LanguageContext";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const t = useLanguage().t.auth;
  const nav = useLanguage().t.nav;

  const [form, setForm] = useState({ username: "", password: "" });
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
      const user = await login(form.username, form.password);
      navigate(homeFor(user));
    } catch (err) {
      setError(
        err.response?.status === 401 ? t.wrong
          : err.response ? t.failed
            : t.offline);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout picture="login" message={t.loginSide}>
      <h2>{t.loginTitle}</h2>
      {location.state?.created && <p style={ui.success}>{t.created}</p>}
      <form onSubmit={handleSubmit}>
        <input name="username" placeholder={t.username} aria-label={t.username} value={form.username}
          onChange={handleChange} required style={ui.input} />
        <input name="password" type="password" placeholder={t.password} aria-label={t.password} value={form.password}
          onChange={handleChange} required style={ui.input} />
        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" disabled={loading} style={{ ...ui.button, background: "var(--shutter)" }}>
          {loading ? t.loginBusy : nav.login}
        </button>
      </form>
      <p>{t.noAccount} <Link to="/register">{nav.register}</Link></p>
    </AuthLayout>
  );
}
