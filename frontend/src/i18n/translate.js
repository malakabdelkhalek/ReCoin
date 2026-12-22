import { APP, FIELDS, SERVER } from "./app";
import { categoryOf } from "../bins/categories";
import { LANGUAGES } from "./texts";

const COLUMN = { fr: 0, tn: 1 }; // place of each language in app.js
const fill = (text, values) => text.replace(/\{(\w+)\}/g, (all, key) => (key in values ? values[key] : all));

// "Pickup #{id}: {items}" becomes a pattern that recognises "Pickup #12: 3 kg Textile"
const PATTERNS = Object.keys(SERVER).map((text) => {
  const names = [];
  const source = text.split(/(\{\w+\})/).map((part) => {
    if (!/^\{\w+\}$/.test(part)) return part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    names.push(part.slice(1, -1));
    return "(.+?)";
  }).join("");
  return { text, names, pattern: new RegExp(`^${source}$`, "s") };
});

/**
 * The translator of one language:
 *   tr("Until {date}", { date })   a text of the pages (i18n/app.js)
 *   tr.server(message)             a message written by the server: notification, history, error
 *   tr.material(name), tr.unit(unit), tr.one(unit)
 */
function makeTranslator(code) {
  const { materials, units, unit: singular } = LANGUAGES.find((l) => l.code === code).texts;
  const column = COLUMN[code];
  const pick = (table, text) => (column === undefined ? undefined : table[text]?.[column]);

  // Arabic script: Latin names and signed numbers keep their own direction inside the sentence
  const write = (text, values) => {
    if (code !== "tn") return fill(text, values);
    const safe = Object.fromEntries(Object.entries(values).map(([k, v]) => [k, /[A-Za-z]/.test(v) ? `\u2068${v}\u2069` : v]));
    return fill(text, safe).replace(/\+\d[\d.]*/g, "\u2066$&\u2069");
  };

  const tr = (text, values = {}) => write(pick(APP, text) ?? text, values);
  tr.material = (name) => materials[categoryOf(name)] || name;
  tr.unit = (unit) => units[unit] || unit;
  tr.one = (unit) => singular[unit] || unit;

  // "12.00 unit Plastic Bottle, 3.00 kg Textile" or "Used Oil, Plastic Bottle"
  const list = (text) => text.split(", ").map((part) => {
    const [, n, unit, name] = part.match(/^([\d.]+) (unit|kg|litre) (.+)$/) || [];
    return n ? `${Number(n)} ${tr.unit(unit)} ${tr.material(name)}` : tr.material(part);
  }).join(", ");

  // 900.00 becomes 900, 2026-12-23 becomes 23/12/2026
  const tidy = (text) => (/^\d+\.\d+$/.test(text) ? String(Number(text)) : text.replace(/^(\d{4})-(\d\d)-(\d\d)$/, "$3/$2/$1"));

  tr.server = (message) => {
    if (typeof message !== "string") return message;
    for (const { text, names, pattern } of PATTERNS) {
      const found = message.match(pattern);
      if (found) {
        const values = {};
        names.forEach((name, i) => { values[name] = name === "items" ? list(found[i + 1]) : tidy(found[i + 1]); });
        return write(pick(SERVER, text) ?? text, values);
      }
    }
    return message; // written by a person, or a new message that is not in the table yet
  };
  tr.field = (name) => pick(FIELDS, name) ?? name.charAt(0).toUpperCase() + name.slice(1).replaceAll("_", " ");
  return tr;
}

const translators = {};
export const translator = (code) => { translators[code] = translators[code] || makeTranslator(code); return translators[code]; };

// For the few places that are not React components (utils/errors.js). Set by LanguageProvider.
let current = "en";
export const setCurrent = (code) => { current = code; };
export const currentTranslator = () => translator(current);
