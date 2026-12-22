import { useState } from "react";
import { Link } from "react-router-dom";
import { PHOTOS } from "./media";
import Photo from "./Photo";

const ROLES = [
  { key: "citizen", name: "Citizens", cta: "Join as a citizen",
    text: "Declare bottles, cans, oil, cardboard or textile. Ask for a home pickup or use a drop-off point on the map, then spend your Coins on local offers." },
  { key: "collector", name: "Collectors", cta: "Join as a collector",
    text: "Accept pickups near you, scan the QR code and enter the real quantity. Group what you collected into lots and sell them to factories." },
  { key: "business", name: "Businesses", cta: "Join as a business",
    text: "Get your waste collected every week or book a bulky pickup. Earn Eco Points and a green label, and publish offers that bring citizens to your door." },
  { key: "factory", name: "Factories", cta: "Join as a factory",
    text: "Publish the materials you need and order sorted lots. Each one shows where its contents came from, while citizens stay anonymous." },
];

export default function Roles({ onPhoto }) {
  const [active, setActive] = useState(ROLES[0]);
  return (
    <section className="roles">
      <div className="roles-list" role="group" aria-label="Who uses ReCoin">
        {ROLES.map((r) => (
          <button key={r.key} type="button" aria-pressed={active.key === r.key} onClick={() => setActive(r)}>{r.name}</button>
        ))}
      </div>
      <div className="roles-detail">
        <Photo key={active.key} photo={PHOTOS[active.key]} tone={active.key} onLoad={() => onPhoto(active.key)} />
        <p>{active.text}</p>
        <Link className="btn btn-glass" to={`/register?role=${active.key}`}>{active.cta}</Link>
      </div>
    </section>
  );
}
