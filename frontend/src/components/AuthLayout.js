import { useLanguage } from "../i18n/LanguageContext";

// Two halves: a photo with a short message, and the form
export default function AuthLayout({ message, children }) {
  const { box } = useLanguage();
  return (
    <div className="auth" {...box}>
      <div className="auth-side"><strong>{message}</strong></div>
      <div className="auth-form">{children}</div>
    </div>
  );
}
