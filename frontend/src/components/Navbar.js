import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { Menu, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import CoinIcon from "./CoinIcon";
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
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false); // phone menu
  useEffect(() => setOpen(false), [pathname]);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <nav className="nav">
      <Link to="/" className="nav-brand"><CoinIcon size={30} />ReCoin</Link>
      {user && <NotificationBell />}
      <button className="nav-toggle" type="button" aria-expanded={open} aria-label={open ? "Close menu" : "Open menu"}
        onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
      <div className="nav-links" data-open={open}>
        {user ? (
          <>
            {user.is_approved &&
              (LINKS[user.role] || []).map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}
            <NavLink to="/profile">{user.username}</NavLink>
            <button type="button" onClick={handleLogout}>Logout</button>
          </>
        ) : (
          <>
            <NavLink to="/login">Login</NavLink>
            <NavLink to="/register">Register</NavLink>
          </>
        )}
      </div>
    </nav>
  );
}
