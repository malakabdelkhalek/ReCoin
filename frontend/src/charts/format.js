// Numbers and months in the language of the page. Tunisian uses the French way of writing numbers.
export const showNumber = (value, code, digits = 0) =>
  Number(value).toLocaleString(code === "en" ? "en-GB" : "fr-FR", { maximumFractionDigits: digits });

export const showMonth = (iso, lang, long) => {
  const [year, month] = iso.split("-").map(Number);
  return new Date(year, month - 1, 1).toLocaleDateString(lang === "en" ? "en-GB" : lang, { month: long ? "long" : "short", year: long ? "numeric" : "2-digit" });
};
