// The ReCoin mark: a brass coin stamped with an R
export default function CoinIcon({ size = 20, className }) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" style={{ verticalAlign: "-0.2em", flex: "none" }}>
      <circle cx="16" cy="16" r="15" fill="#e3a72f" />
      <circle cx="16" cy="16" r="11.6" fill="none" stroke="#8a5f0c" strokeWidth="1.4" />
      <path d="M12.6 22V10.2h4.1a3.7 3.7 0 0 1 0 7.4h-4.1m4.4 0 3.6 4.4" fill="none" stroke="#6d4a06" strokeWidth="2.8" />
    </svg>
  );
}
