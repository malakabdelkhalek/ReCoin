import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import api from "../api/axios";
import { fill, useLanguage } from "../i18n/LanguageContext";
import { Bell } from "lucide-react";

// Bell icon with unread counter. Polls the API every 15 seconds.
export default function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const location = useLocation();
  const { t } = useLanguage();

  useEffect(() => {
    let alive = true;
    const load = () =>
      api.get("/notifications/unread-count/")
        .then((r) => alive && setUnread(r.data.unread))
        .catch(() => {});
    load();
    const timer = setInterval(load, 15000);
    return () => { alive = false; clearInterval(timer); };
  }, [location.pathname]); // also refresh when changing page

  return (
    <Link to="/notifications" className="nav-bell" aria-label={fill(t.nav.unread, { n: unread })}>
      <Bell size={22} />
      {unread > 0 && <span>{unread > 99 ? "99+" : unread}</span>}
    </Link>
  );
}
