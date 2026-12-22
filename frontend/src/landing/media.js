// Photos and video of the landing page. Put the files in frontend/public/media/ with these exact names.
// If you use another picture, change its credit and link here too.
// A missing file is replaced by a coloured panel, and its credit is not shown.
export const PHOTOS = {
  citizen: { file: "citizen.jpg", alt: "Plastic bottles sorted for recycling", credit: "Jas Min on Unsplash",
    url: "https://unsplash.com/photos/CIItgnBEOgw" },
  collector: { file: "collector.jpg", alt: "A collector with recyclable waste", credit: "Xavier Messina on Pexels",
    url: "https://www.pexels.com/photo/cleaner-holding-bag-with-plastic-bottles-12491634/" },
  business: { file: "business.jpg", alt: "The counter of a local café", credit: "RDNE Stock project on Pexels",
    url: "https://www.pexels.com/photo/cashier-taking-orders-from-customers-4921259/" },
  factory: { file: "factory.jpg", alt: "Bales of compressed recyclable material", credit: "Jenya Shportiak on Unsplash",
    url: "https://unsplash.com/s/photos/paper-recycling" },
};

export const VIDEO = {
  file: "sorting.mp4", credit: "Pressmaster on Pexels",
  url: "https://www.pexels.com/video/workers-sorting-out-trash-in-a-conveyor-in-a-recycling-plant-3195440/",
};

export const mediaUrl = (file) => `${process.env.PUBLIC_URL}/media/${file}`;
