import { createContext, useContext, useState } from "react";
import { LANGUAGES } from "./texts";
import { setCurrent, translator } from "./translate";

const LanguageContext = createContext(null);
const find = (code) => LANGUAGES.find((l) => l.code === code);

function firstLanguage() {
  const saved = find(localStorage.getItem("language"));
  if (saved) return saved;
  const browser = (navigator.language || "").toLowerCase();
  return find(browser.startsWith("fr") ? "fr" : browser.startsWith("ar") ? "tn" : "en");
}

export function LanguageProvider({ children }) {
  const [language, setLanguage] = useState(firstLanguage);
  setCurrent(language.code);
  const choose = (code) => {
    localStorage.setItem("language", code);
    setLanguage(find(code));
  };
  return <LanguageContext.Provider value={{ language, choose }}>{children}</LanguageContext.Provider>;
}

/**
 * const { t, box, choose } = useLanguage();
 * t.hero.title   the text in the chosen language
 * {...box}       put on the outer element of a translated part: sets its language and direction
 */
export function useLanguage() {
  const { language, choose } = useContext(LanguageContext);
  return { t: language.texts, code: language.code, rtl: language.dir === "rtl", box: { lang: language.html, dir: language.dir }, choose };
}

// const tr = useTr(); tr("Save changes"): the texts of the pages inside the app, see translate.js
export const useTr = () => translator(useContext(LanguageContext).language.code);

// "{n} each" with { n: 5 } gives "5 each"
export const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, key) => values[key]);
