import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Info } from "lucide-react";
import api from "../api/axios";
import { showNumber } from "../charts/format";
import "../charts/charts.css";
import Winners from "../components/Winners";
import { useAuth } from "../context/AuthContext";
import { useLanguage, useTr } from "../i18n/LanguageContext";
import ui from "../styles/ui";
import { CATEGORIES } from "../utils/awards";
import { apiError } from "../utils/errors";
import "./awards.css";

// US21: the best recyclers of the month or the year, and the winners of the Green Awards.
export default function Rankings() {
  const tr = useTr();
  const { code } = useLanguage();
  const { user } = useAuth();
  const [period, setPeriod] = useState("year");
  const [data, setData] = useState(null);
  const [editions, setEditions] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => { api.get("/awards/").then((r) => setEditions(r.data)).catch(() => {}); }, []);
  useEffect(() => {
    let current = true; // the answer of an older choice is ignored
    api.get("/awards/rankings/", { params: { period } }).then((r) => current && setData(r.data)).catch((err) => setError(apiError(err)));
    return () => { current = false; };
  }, [period]);

  const kg = (v) => `${showNumber(v, code, v < 10 ? 1 : 0)} ${tr.unit("kg")}`;
  const mine = data?.categories.find((c) => c.mine)?.mine;
  const person = ["citizen", "collector"].includes(user.role);

  return (
    <div style={ui.container}>
      <h2>{tr("Rankings")}</h2>
      <p style={ui.muted}>{tr("By weight, after the check of the collector.")}</p>
      {error && <p style={ui.error}>{error}</p>}

      {editions.map((e, i) => i === 0 ? (
        <section key={e.year}><h3>ReCoin Green Awards {e.year}</h3><Winners awards={e.awards} /></section>
      ) : (
        <details className="more" key={e.year}><summary>ReCoin Green Awards {e.year}</summary><Winners awards={e.awards} /></details>
      ))}

      <div className="filters">
        <label>{tr("Period")}
          <select value={period} onChange={(e) => setPeriod(e.target.value)}><option value="year">{tr("This year")}</option><option value="month">{tr("This month")}</option></select>
        </label>
      </div>
      {!data ? !error && <p>{tr("Loading…")}</p> : (
        <>
          {mine && <p><strong>{tr("Your place: {n} of {total}, with {kg}.", { n: mine.position, total: mine.out_of, kg: kg(mine.kg) })}</strong></p>}
          {person && !user.show_in_rankings && <p className="note"><Info size={19} /><span>{tr("Other people do not see your name here.")} <Link to="/profile">{tr("Change this in your profile")}</Link></span></p>}
          {data.simulated && <p className="note"><Info size={19} />{tr("These rankings include simulated accounts, made for the demonstration.")}</p>}
          {data.categories.length === 0 && <p>{tr("Nothing was collected in this period yet.")}</p>}
          <div className="ranks">
            {data.categories.map((c) => (
              <section key={c.category}>
                <h3>{tr(CATEGORIES[c.category])}</h3>
                <ol>{c.rows.map((r) => (
                  <li key={r.position} data-me={r.me}><b>{r.position}</b><span>{r.name || tr("Anonymous")}{r.me && ` (${tr("you")})`}</span><span>{kg(r.kg)}</span></li>
                ))}</ol>
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
