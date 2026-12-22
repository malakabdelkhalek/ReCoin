import { useState } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import AuthLayout from "../../components/AuthLayout";
import ui from "../../styles/ui";

const ROLES = ["citizen", "business", "collector", "factory"];

export default function Register() {
  const navigate = useNavigate();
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
        state: { message: "Account created. Please log in." },
      });
    } catch (err) {
      setError(apiError(err, "Registration failed."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout message="One account. Every bottle counts.">
      <h2>Create your ReCoin account</h2>
      <form onSubmit={handleSubmit}>
        <input name="username" placeholder="Username" aria-label="Username" value={form.username}
          onChange={handleChange} required style={ui.input} />
        <input name="email" type="email" placeholder="Email" aria-label="Email" value={form.email}
          onChange={handleChange} required style={ui.input} />
        <input name="password" type="password" placeholder="Password" aria-label="Password" value={form.password}
          onChange={handleChange} required style={ui.input} />
        <select name="role" aria-label="Account type" value={form.role} onChange={handleChange} style={ui.input}>
          {ROLES.map((r) => (
            <option key={r} value={r}>{r.charAt(0).toUpperCase() + r.slice(1)}</option>
          ))}
        </select>
        <input name="phone" placeholder="Phone (optional)" aria-label="Phone (optional)" value={form.phone}
          onChange={handleChange} style={ui.input} />
        <input name="address" placeholder="Address (optional)" aria-label="Address (optional)" value={form.address}
          onChange={handleChange} style={ui.input} />

        {/* Non-citizen accounts need admin approval — let the user know */}
        {form.role !== "citizen" && (
          <p style={{ ...ui.muted, background: "var(--glass-tint)", padding: 12, borderRadius: 8, margin: 0 }}>
            {form.role.charAt(0).toUpperCase() + form.role.slice(1)} accounts are checked by an admin first. You can log in, and your tools open once you are approved.
          </p>
        )}

        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" disabled={loading} style={ui.button}>
          {loading ? "Creating account…" : "Register"}
        </button>
      </form>
      <p>Already have an account? <Link to="/login">Log in</Link></p>
    </AuthLayout>
  );
}
