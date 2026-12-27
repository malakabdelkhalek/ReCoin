import { scene } from "../landing/street";
import { useLanguage } from "../i18n/LanguageContext";

// The street fills the page: a short message in its sky, and the form on a card
export default function AuthLayout({ picture, message, children }) {
  const { box } = useLanguage();
  return (
    <div className="auth" {...box} style={{ backgroundImage: `url("${scene(picture)}")` }}>
      <strong>{message}</strong>
      <div className="auth-card">{children}</div>
    </div>
  );
}
