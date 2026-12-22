import { useCallback, useEffect, useState } from "react";
import { Info } from "lucide-react";
import api from "../../api/axios";
import "../../charts/charts.css";
import Winners from "../../components/Winners";
import { useTr } from "../../i18n/LanguageContext";
import ui from "../../styles/ui";
import { showDateTime } from "../../utils/dates";
import { apiError } from "../../utils/errors";
import "../awards.css";

const THIS_YEAR = new Date().getFullYear();

// US21: the admin looks at the winners of a year, then publishes them.
export default function GreenAwards() {
  const tr = useTr();
  const [year, setYear] = useState(THIS_YEAR);
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const url = `/awards/editions/${year}/`;

  const load = useCallback(() => { setData(null); setError(null); api.get(`/awards/editions/${year}/`).then((r) => setData(r.data)).catch((err) => setError(apiError(err))); }, [year]);
  useEffect(() => { load(); }, [load]);

  const act = async (method, question) => {
    if (!window.confirm(question)) return;
    setBusy(true); setError(null);
    try { setData((await api[method](url)).data); } catch (err) { setError(apiError(err)); }
    setBusy(false);
  };
  const publish = () => act("post", tr(data.finished ? "Publish the awards of {year}? Everyone will see them and the winners will be told."
    : "{year} is not finished: the winners can still change. Publish anyway?", { year }));
  const cancel = () => act("delete", tr("Take back the awards of {year}? The certificates and the promotions will be removed.", { year }));

  return (
    <div style={ui.container}>
      <h2>ReCoin Green Awards</h2>
      <p style={ui.muted}>{tr("The first of each category wins a certificate. Businesses and factories are also in front on the map for a year.")}</p>
      <div className="filters">
        <label>{tr("Year")}
          <select value={year} onChange={(e) => setYear(Number(e.target.value))}>{[0, 1, 2, 3].map((n) => <option key={n}>{THIS_YEAR - n}</option>)}</select>
        </label>
        {data && !data.published_at && data.awards.length > 0 && <button type="button" style={ui.button} disabled={busy} onClick={publish}>{tr("Publish the awards")}</button>}
        {data?.published_at && <button type="button" style={ui.ghostButton} disabled={busy} onClick={cancel}>{tr("Take back the publication")}</button>}
      </div>
      {error && <p style={ui.error}>{error}</p>}
      {!data ? !error && <p>{tr("Loading…")}</p> : (
        <>
          {data.simulated && <p className="note"><Info size={19} />{tr("Some winners are simulated accounts, made for the demonstration.")}</p>}
          <p><strong>{data.published_at ? tr("Published {date}", { date: showDateTime(data.published_at) }) : data.awards.length ? tr("Not published yet. If you publish now, the winners are:") : tr("Nothing was collected this year.")}</strong></p>
          <Winners awards={data.awards} />
        </>
      )}
    </div>
  );
}
