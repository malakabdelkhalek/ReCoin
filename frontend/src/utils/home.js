// First page of each role after login (also where the logo leads).
const HOME = {
  admin: "/admin/pending",
  citizen: "/wallet",
  collector: "/collector/pickups",
  business: "/business/offers",
  factory: "/factory/lots",
};

export function homeFor(user) {
  if (!user) return "/login";
  return (user.is_approved && HOME[user.role]) || "/profile";
}
