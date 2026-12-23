// Pictures of the journey: a = the can turns, c = it is crushed, d = the Coin stands up, e = the Coin turns
export const FRAMES = { a: 24, c: 30, d: 10, e: 24 };
export const frameUrl = (part, i) => `${process.env.PUBLIC_URL}/models/journey/${part}${String(i).padStart(2, "0")}.webp`;
