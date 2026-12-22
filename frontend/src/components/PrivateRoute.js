import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../i18n/LanguageContext";

// Redirects to /login if the user is not authenticated.
// Optionally restricts to a role (string) or several roles (array).
export default function PrivateRoute({ children, role }) {
  const { user } = useAuth();
  const { box } = useLanguage();

  if (!user) return <Navigate to="/login" replace />;
  const allowed = Array.isArray(role) ? role : role ? [role] : null;
  if (allowed && !allowed.includes(user.role)) return <Navigate to="/profile" replace />;

  // Partners waiting for approval only have their profile and notifications
  if (allowed && !user.is_approved) return <Navigate to="/profile" replace />;

  return <div {...box}>{children}</div>; // language and writing direction of the page
}
