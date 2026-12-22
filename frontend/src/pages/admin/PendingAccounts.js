import { useEffect, useState } from "react";
import api from "../../api/axios";
import { apiError } from "../../utils/errors";
import ui from "../../styles/ui";

export default function PendingAccounts() {
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get("/users/admin/pending/")
      .then((r) => setAccounts(r.data))
      .catch(() => setError("Could not load the accounts."))
      .finally(() => setLoading(false));
  }, []);

  const approve = async (userId) => {
    setError(null);
    try {
      await api.post(`/users/admin/approve/${userId}/`);
      setAccounts((list) => list.filter((a) => a.id !== userId)); // remove from the list after approval
    } catch (err) {
      setError(apiError(err, "Could not approve this account."));
    }
  };

  if (loading) return <p style={ui.container}>Loading…</p>;

  return (
    <div style={ui.container}>
      <h2>Pending Account Approvals</h2>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      {accounts.length === 0 ? (
        <p>No accounts waiting for approval.</p>
      ) : (
        <table style={ui.table}>
          <thead>
            <tr>
              <th style={ui.th}>Username</th><th style={ui.th}>Email</th><th style={ui.th}>Role</th><th style={ui.th}>Joined</th><th style={ui.th}>Action</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((a) => (
              <tr key={a.id}>
                <td style={ui.td}>{a.username}</td>
                <td style={ui.td}>{a.email}</td>
                <td style={ui.td}>{a.role}</td>
                <td style={ui.td}>{new Date(a.date_joined).toLocaleDateString()}</td>
                <td style={ui.td}>
                  <button onClick={() => approve(a.id)} style={ui.smallButton}>
                    Approve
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
