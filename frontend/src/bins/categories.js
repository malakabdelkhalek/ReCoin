// The recycling categories: bin colour, 3D object (node of public/models/recoin.glb) and photo of each one.
// Materials come from the database; "match" finds the category from the name typed by the admin.
// A material that matches nothing gets a dark grey bin and still works.
export const CATEGORIES = {
  plastic: { match: /plasti|pet\b/i, color: "#f0b400", model: "Plastic" },
  aluminium: { match: /alumi|\bcans?\b|metal/i, color: "#8d989f", model: "Aluminium" },
  glass: { match: /glass|verre/i, color: "#1f8a4c", model: "Glass" },
  cardboard: { match: /cardboard|carton|paper/i, color: "#2462c4", model: "Cardboard" },
  textile: { match: /textil|cloth|fabric/i, color: "#d4552b", model: "Textile" },
  oil: { match: /\boil|huile/i, color: "#74451f", model: "Oil" },
  electronics: { match: /electr|batter|e-waste/i, color: "#b92d2a", model: "Electronics" },
};
const ORDER = Object.keys(CATEGORIES);
const OTHER = { color: "#4a5157", model: null };

export const categoryOf = (name) => ORDER.find((key) => CATEGORIES[key].match.test(name)) || null;
// Pictures of the bin for devices without 3D: 12 frames side by side, from closed to open with the object fallen in
export const strip = (name) => `${process.env.PUBLIC_URL}/models/still/${categoryOf(name) || "other"}.webp`;
export const look = (name) => CATEGORIES[categoryOf(name)] || OTHER;

// Same order everywhere, unknown materials last
export const sortMaterials = (materials) => {
  const rank = (m) => { const i = ORDER.indexOf(categoryOf(m.name)); return i < 0 ? ORDER.length : i; };
  return [...materials].sort((a, b) => rank(a) - rank(b));
};
