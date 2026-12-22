import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { homeFor } from "./utils/home";
import PrivateRoute from "./components/PrivateRoute";
import Navbar from "./components/Navbar";
import { LanguageProvider } from "./i18n/LanguageContext";
import CursorFlake from "./components/CursorFlake";
import Landing from "./landing/Landing";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import Profile from "./pages/citizen/Profile";
import DeclareWaste from "./pages/citizen/DeclareWaste";
import Map from "./pages/citizen/Map";
import Pickups from "./pages/citizen/Pickups";
import Wallet from "./pages/citizen/Wallet";
import Offers from "./pages/citizen/Offers";
import CollectorPickups from "./pages/collector/CollectorPickups";
import ValidateCollection from "./pages/collector/ValidateCollection";
import BusinessOffers from "./pages/business/BusinessOffers";
import BusinessCoupons from "./pages/business/BusinessCoupons";
import BusinessPickups from "./pages/business/BusinessPickups";
import EcoPoints from "./pages/business/EcoPoints";
import CollectorBusinessPickups from "./pages/collector/CollectorBusinessPickups";
import CollectorLots from "./pages/collector/CollectorLots";
import FactoryLots from "./pages/factory/FactoryLots";
import FactoryOrders from "./pages/factory/FactoryOrders";
import Notifications from "./pages/Notifications";
import PendingAccounts from "./pages/admin/PendingAccounts";
import Certificate from "./pages/Certificate";
import Rankings from "./pages/Rankings";
import GreenAwards from "./pages/admin/GreenAwards";
import Report from "./pages/admin/Report";
import Alerts from "./pages/admin/Alerts";
import CollectorRoute from "./pages/collector/CollectorRoute";
import "leaflet/dist/leaflet.css";

// The chart library is only downloaded by the people who open these pages
const Impact = lazy(() => import("./pages/admin/Impact"));
const Forecasts = lazy(() => import("./pages/factory/Forecasts"));

const EVERYONE = ["citizen", "collector", "business", "factory", "admin"]; // once approved
const guard = (element, role) => <PrivateRoute role={role}><Suspense fallback={null}>{element}</Suspense></PrivateRoute>;

// Logo or "/": visitors see the landing page, users their own first page
function Home() {
  const { user } = useAuth();
  if (!user) return <Landing />;
  return <Navigate to={homeFor(user)} replace />;
}

export default function App() {
  return (
    <LanguageProvider>
    <BrowserRouter>
      <AuthProvider>
        <CursorFlake />
        <Navbar />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Any logged-in user */}
          <Route path="/profile" element={guard(<Profile />)} />
          <Route path="/map" element={guard(<Map />)} />
          <Route path="/rankings" element={guard(<Rankings />, EVERYONE)} />
          <Route path="/certificate/:code" element={guard(<Certificate />, EVERYONE)} />
          <Route path="/notifications" element={guard(<Notifications />)} />

          {/* Citizen */}
          <Route path="/declare" element={guard(<DeclareWaste />, "citizen")} />
          <Route path="/pickups" element={guard(<Pickups />, "citizen")} />
          <Route path="/wallet" element={guard(<Wallet />, "citizen")} />
          <Route path="/offers" element={guard(<Offers />, "citizen")} />

          {/* Collector */}
          <Route path="/collector/pickups" element={guard(<CollectorPickups />, "collector")} />
          <Route path="/collector/validate" element={guard(<ValidateCollection />, "collector")} />
          <Route path="/collector/business-pickups" element={guard(<CollectorBusinessPickups />, "collector")} />
          <Route path="/collector/route" element={guard(<CollectorRoute />, "collector")} />
          <Route path="/collector/lots" element={guard(<CollectorLots />, "collector")} />

          {/* Business */}
          <Route path="/business/offers" element={guard(<BusinessOffers />, "business")} />
          <Route path="/business/coupons" element={guard(<BusinessCoupons />, "business")} />
          <Route path="/business/pickups" element={guard(<BusinessPickups />, "business")} />
          <Route path="/business/eco-points" element={guard(<EcoPoints />, ["business", "factory"])} />

          {/* Factory */}
          <Route path="/factory/lots" element={guard(<FactoryLots />, "factory")} />
          <Route path="/factory/orders" element={guard(<FactoryOrders />, "factory")} />

          <Route path="/factory/forecasts" element={guard(<Forecasts />, "factory")} />

          {/* Admin */}
          <Route path="/admin/impact" element={guard(<Impact />, "admin")} />
          <Route path="/admin/awards" element={guard(<GreenAwards />, "admin")} />
          <Route path="/admin/report" element={guard(<Report />, "admin")} />
          <Route path="/admin/alerts" element={guard(<Alerts />, "admin")} />
          <Route path="/admin/pending" element={guard(<PendingAccounts />, "admin")} />

          {/* Default redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
    </LanguageProvider>
  );
}
