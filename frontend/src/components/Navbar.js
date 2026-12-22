import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import NotificationBell from "./NotificationBell";

const LINKS = {
  citizen: [
    ["/declare", "Declare Waste"],
    ["/pickups", "Pickups"],
    ["/wallet", "My Coins"],
    ["/offers", "Offers"],
    ["/map", "Map"],
  ],
  collector: [
    ["/collector/pickups", "Pickup Requests"],
    ["/collector/validate", "Scan & Validate"],
    ["/collector/business-pickups", "Business Pickups"],
    ["/collector/lots", "Lots"],
    ["/map", "Map"],
  ],
  business: [
    ["/business/offers", "My Offers"],
    ["/business/coupons", "Coupons"],
    ["/business/pickups", "Pickups"],
    ["/business/eco-points", "Eco Points"],
    ["/map", "Map"],
  ],
  factory: [
    ["/factory/lots", "Lots"],
    ["/factory/orders", "Orders"],
    ["/business/eco-points", "Eco Points"],
  ],
  admin: [["/admin/pending", "Pending Accounts"]],
};

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <nav style={styles.nav}>
      <Link to="/" style={styles.brand}>ReCoin ♻️</Link>
      <div style={styles.links}>
        {user ? (
          <>
            {user.is_approved &&
              (LINKS[user.role] || []).map(([to, label]) => (
                <Link key={to} to={to} style={styles.link}>{label}</Link>
              ))}
            <NotificationBell />
            <Link to="/profile" style={styles.link}>{user.username}</Link>
            <button onClick={handleLogout} style={styles.button}>Logout</button>
          </>
        ) : (
          <>
            <Link to="/login" style={styles.link}>Login</Link>
            <Link to="/register" style={styles.link}>Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}

const styles = {
  nav: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "12px 24px",
    backgroundColor: "#2e7d32",
    color: "white",
    flexWrap: "wrap",
    gap: 8,
  },
  brand: {
    color: "white",
    textDecoration: "none",
    fontWeight: "bold",
    fontSize: "1.2rem",
  },
  links: { display: "flex", gap: "16px", alignItems: "center", flexWrap: "wrap" },
  link: { color: "white", textDecoration: "none" },
  button: {
    background: "transparent",
    border: "1px solid white",
    color: "white",
    padding: "4px 12px",
    cursor: "pointer",
    borderRadius: "4px",
  },
};
