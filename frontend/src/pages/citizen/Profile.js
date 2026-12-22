import { useState } from "react";
import { useAuth } from "../../context/AuthContext";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import ui from "../../styles/ui";

export default function Profile() {
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({ phone: user.phone, address: user.address });
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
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
      setError(apiError(err, "Failed to update profile."));
    }
  };

  return (
    <div style={ui.container}>
      <h2>My Profile</h2>
      <p><strong>Username:</strong> {user.username}</p>
      <p><strong>Email:</strong> {user.email}</p>
      <p><strong>Role:</strong> {user.role}</p>
      <p><strong>Status:</strong> {user.is_approved ? "Approved" : "Pending approval"}</p>

      <h3>Edit Profile</h3>
      <form onSubmit={handleSubmit} style={ui.form}>
        <input name="phone" placeholder="Phone" value={form.phone}
          onChange={handleChange} style={ui.input} />
        <input name="address" placeholder="Address" value={form.address}
          onChange={handleChange} style={ui.input} />
        {saved && <p style={ui.success}>Profile updated.</p>}
        {error && <p style={ui.error}>{error}</p>}
        <button type="submit" style={ui.button}>Save changes</button>
      </form>
    </div>
  );
}
