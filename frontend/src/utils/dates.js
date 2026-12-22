// "YYYY-MM-DD" in the user's own time zone (toISOString() would use UTC and be a day off at night).
export function localDate(daysFromToday = 0) {
  const d = new Date();
  d.setDate(d.getDate() + daysFromToday);
  const two = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

// Day first in the three languages, as in Tunisia: 22/12/2026
export const showDate = (value) => new Date(value).toLocaleDateString("en-GB");
export const showDateTime = (value) => new Date(value).toLocaleString("en-GB", { dateStyle: "short", timeStyle: "short" });
