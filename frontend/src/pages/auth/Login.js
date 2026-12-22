import { useState } from "react";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { homeFor } from "../../utils/home";
import AuthLayout from "../../components/AuthLayout";
import ui from "../../styles/ui";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  // Message passed from Register page after successful sign-up
  const message = location.state?.message;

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
        err.response?.status === 401 ? "Wrong username or password."
          : err.response ? "Something went wrong. Please try again."
            : "Can't reach the server. Check that it is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout message="Welcome back. What did you empty today?">
      <h2>Log in to ReCoin</h2>
      {message && <p style={ui.success}>{message}</p>}
      <form onSubmit={handleSubmit}>
        <input name="username" placeholder="Username" aria-label="Username" value={form.username}
          onChange={handleChange} required style={ui.input} />
        <input name="password" type="password" placeholder="Password" aria-label="Password" value={form.password}
          onChange={handleChange} required style={ui.input} />
        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" disabled={loading} style={ui.button}>
          {loading ? "Logging in…" : "Login"}
        </button>
      </form>
      <p>No account yet? <Link to="/register">Register</Link></p>
    </AuthLayout>
  );
}
