import { LANGUAGES } from "../i18n/texts";
import { useLanguage } from "../i18n/LanguageContext";

export default function LanguageSwitch() {
  const { t, code, choose } = useLanguage();
  return (
    <div className="lang" role="group" aria-label={t.nav.language}>
      {LANGUAGES.map((l) => (
        <button key={l.code} type="button" lang={l.html} title={l.name} aria-pressed={l.code === code}
          onClick={() => choose(l.code)}>{l.label}</button>
      ))}
    </div>
  );
}
