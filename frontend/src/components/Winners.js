import { Link } from "react-router-dom";
import { Award } from "lucide-react";
import { showNumber } from "../charts/format";
import { useLanguage, useTr } from "../i18n/LanguageContext";
import { AWARDS } from "../utils/awards";

export default function Winners({ awards }) {
  const tr = useTr();
  const { code } = useLanguage();
  return (
    <ul className="winners">
      {awards.map((a) => (
        <li key={a.category}>
          <Award size={26} aria-hidden="true" />
          <div>
            <small>{tr(AWARDS[a.category])}</small>
            <strong>{a.name || tr("Anonymous")}</strong>
            <small>{showNumber(a.kg, code)} {tr.unit("kg")}{a.name && !a.public && ` · ${tr("name not shown to others")}`}</small>
            {a.code && <Link to={`/certificate/${a.code}`}>{tr("Certificate")}</Link>}
          </div>
        </li>
      ))}
    </ul>
  );
}
