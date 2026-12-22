// Photos of the public pages, in frontend/public/media/. If you change a picture, change its credit here too.
// All from Pexels: free to use, but never make it look like a person in a photo supports or works for ReCoin.
export const PHOTOS = {
  hero: { file: "hero.jpg", credit: "Kaboompics", url: "https://www.pexels.com/photo/crop-man-crushing-plastic-bottle-4498091/" },
  jendouba: { file: "jendouba.jpg", credit: "Mahmoud Yahyaoui", url: "https://www.pexels.com/photo/pollution-river-tunisia-28386679/" },
  sidi: { file: "sidi-bou-said.jpg", credit: "Mahmoud Yahyaoui", url: "https://www.pexels.com/photo/cafe-patio-overlooking-sea-in-sidi-bou-said-20190776/" },
  hand: { file: "hand.jpg", credit: "MART PRODUCTION", url: "https://www.pexels.com/photo/photo-of-a-person-s-hand-holding-a-bottle-of-water-8217498/" },
};
export const photo = (key) => `${process.env.PUBLIC_URL}/media/${PHOTOS[key].file}`;
export const background = (key) => ({ backgroundImage: `url("${photo(key)}")` });
