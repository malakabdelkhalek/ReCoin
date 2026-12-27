import { useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { scene } from "../landing/street";

// The part of the street that goes with each page. The other pages have none: maps, tables and admin
const PLACES = {
  cafe: ["/wallet", "/offers", "/business/offers", "/business/coupons"],
  truck: ["/pickups", "/collector/pickups", "/collector/route", "/collector/validate", "/collector/business-pickups", "/business/pickups"],
  depot: ["/collector/lots", "/factory/lots", "/factory/orders"],
};

export default function StreetStrip() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const place = user && Object.keys(PLACES).find((p) => PLACES[p].includes(pathname));
  return place ? <div className="street-strip" style={{ backgroundImage: `url("${scene(`strip-${place}`)}")` }} aria-hidden="true" /> : null;
}
