// Two halves: a short message on plastic flakes, and the form
export default function AuthLayout({ message, children }) {
  return (
    <div className="auth">
      <div className="auth-side flakes"><strong>{message}</strong></div>
      <div className="auth-form">{children}</div>
    </div>
  );
}
