import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Printer } from "lucide-react";
import api from "../api/axios";
import { showNumber } from "../charts/format";
import CoinIcon from "../components/CoinIcon";
import { useLanguage, useTr } from "../i18n/LanguageContext";
import ui from "../styles/ui";
import { AWARDS } from "../utils/awards";
import { showDate } from "../utils/dates";
import { apiError } from "../utils/errors";
import "./awards.css";

// Printed by the browser, which can also save it as a PDF
export default function Certificate() {
  const tr = useTr();
  const { code: language } = useLanguage();
  const { code } = useParams();
  const [a, setA] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { api.get(`/awards/certificates/${code}/`).then((r) => setA(r.data)).catch((err) => setError(apiError(err))); }, [code]);

  if (!a) return <div style={ui.container}><p style={error ? ui.error : undefined}>{error || tr("Loading…")}</p></div>;
  return (
    <div style={ui.container}>
      <p className="no-print"><button type="button" style={ui.button} onClick={() => window.print()}><Printer size={18} style={{ verticalAlign: "-4px" }} /> {tr("Print or save as PDF")}</button></p>
      <article className="paper certificate">
        <CoinIcon size={64} />
        <p>ReCoin Green Awards {a.year}</p>
        <h2 style={{ margin: 0 }}>{tr(AWARDS[a.category])}</h2>
        <p className="who">{a.name || tr("Anonymous")}</p>
        <p>{tr(a.category === "factory" ? "{kg} kg of recycled material bought in {year}" : a.category === "collector" ? "{kg} kg of waste collected in {year}" : "{kg} kg of waste given to recycling in {year}", { kg: showNumber(a.kg, language), year: a.year })}</p>
        {a.simulated && <p><strong>{tr("Demonstration: simulated account")}</strong></p>}
        <p className="code">{showDate(a.published_at)} · <bdi dir="ltr">{a.code}</bdi></p>
      </article>
    </div>
  );
}
