import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import api from "../api/axios";

// Bell icon with unread counter. Polls the API every 15 seconds.
export default function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const location = useLocation();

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
    <Link to="/notifications" style={styles.bell} title="Notifications">
      🔔
      {unread > 0 && <span style={styles.count}>{unread > 99 ? "99+" : unread}</span>}
    </Link>
  );
}

const styles = {
  bell: { position: "relative", color: "white", textDecoration: "none", fontSize: "1.2rem" },
  count: {
    position: "absolute", top: -8, right: -12, background: "#ffca28", color: "#333",
    borderRadius: 10, padding: "0 6px", fontSize: "0.7rem", fontWeight: "bold",
  },
};
