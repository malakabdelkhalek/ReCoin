import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { Menu, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../i18n/LanguageContext";
import CoinIcon from "./CoinIcon";
import LanguageSwitch from "./LanguageSwitch";
import NotificationBell from "./NotificationBell";

// Their names are in i18n/texts.js
const LINKS = {
  citizen: [
    "/declare",
    "/pickups",
    "/wallet",
    "/offers",
    "/map",
    "/rankings",
  ],
  collector: [
    "/collector/pickups",
    "/collector/route",
    "/collector/validate",
    "/collector/business-pickups",
    "/collector/lots",
    "/map",
    "/rankings",
  ],
  business: [
    "/business/offers",
    "/business/coupons",
    "/business/pickups",
    "/business/eco-points",
    "/map",
    "/rankings",
  ],
  factory: [
    "/factory/lots",
    "/factory/orders",
    "/factory/forecasts",
    "/business/eco-points",
    "/rankings",
  ],
  admin: ["/admin/impact", "/admin/report", "/admin/awards", "/rankings", "/admin/pending", "/admin/alerts"],
};

export default function Navbar() {
  const { user, logout } = useAuth();
  const { t, box } = useLanguage();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false); // phone menu
  useEffect(() => setOpen(false), [pathname]);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <nav className={`nav${!user && pathname === "/" ? " nav-over" : ""}${["/login", "/register"].includes(pathname) ? " nav-light" : ""}`} {...box}>
      <Link to="/" className="nav-brand"><CoinIcon size={30} />ReCoin</Link>
      <LanguageSwitch />
      {user && <NotificationBell />}
      <button className="nav-toggle" type="button" aria-expanded={open} aria-label={open ? t.nav.close : t.nav.open}
        onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
      <div className="nav-links" data-open={open}>
        {user ? (
          <>
            {user.is_approved &&
              (LINKS[user.role] || []).map((to) => <NavLink key={to} to={to}>{t.links[to]}</NavLink>)}
            <NavLink to="/profile">{user.username}</NavLink>
            <button type="button" onClick={handleLogout}>{t.nav.logout}</button>
          </>
        ) : (
          <>
            <NavLink to="/login">{t.nav.login}</NavLink>
            <NavLink to="/register">{t.nav.register}</NavLink>
          </>
        )}
      </div>
    </nav>
  );
}
