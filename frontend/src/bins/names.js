import { fill } from "../i18n/LanguageContext";
import { categoryOf } from "./categories";

// Name of a material in the visitor's language; a material that the admin invented keeps its own name
export const materialName = (name, t) => t.materials[categoryOf(name)] || name;
export const unitName = (unit, t) => t.units[unit] || unit;
export const rateText = (m, t) => fill(t.rate, { n: Number(m.coins_per_unit), unit: t.unit[m.unit] || m.unit });
