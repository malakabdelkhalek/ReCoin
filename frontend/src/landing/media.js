// Photos of the public pages, in frontend/public/media/. If you change a picture, change its credit here too.
// All from Pexels: free to use, but never make it look like a person in a photo supports or works for ReCoin.
export const PHOTOS = {
  plastic: { file: "plastic.jpg", credit: "Kaboompics", url: "https://www.pexels.com/photo/crop-man-crushing-plastic-bottle-4498091/" },
  aluminium: { file: "aluminium.jpg", credit: "Ron Lach", url: "https://www.pexels.com/photo/a-person-holding-a-crushed-can-8287259/" },
  glass: { file: "glass.jpg", credit: "Ron Lach", url: "https://www.pexels.com/photo/a-person-holding-a-clear-glass-bottle-8287258/" },
  cardboard: { file: "cardboard.jpg", credit: "Alex Fu", url: "https://www.pexels.com/photo/garbage-lot-2967770/" },
  textile: { file: "textile.jpg", credit: "NEOSiAM", url: "https://www.pexels.com/photo/pile-of-colorful-clothes-for-recycling-or-donation-38909990/" },
  oil: { file: "oil.jpg", credit: "Ron Lach", url: "https://www.pexels.com/photo/a-bunch-of-potato-slices-frying-in-a-stainless-steel-deep-fryer-8879634/" },
  electronics: { file: "electronics.jpg", credit: "RETURN E-Waste", url: "https://www.pexels.com/photo/stacked-circuit-boards-showcasing-e-waste-recycling-38411741/" },
  jendouba: { file: "jendouba.jpg", credit: "Mahmoud Yahyaoui", url: "https://www.pexels.com/photo/pollution-river-tunisia-28386679/" },
  sidi: { file: "sidi-bou-said.jpg", credit: "Mahmoud Yahyaoui", url: "https://www.pexels.com/photo/cafe-patio-overlooking-sea-in-sidi-bou-said-20190776/" },
};
export const photo = (key) => `${process.env.PUBLIC_URL}/media/${PHOTOS[key].file}`;
export const background = (key) => ({ backgroundImage: `url("${photo(key)}")` });
