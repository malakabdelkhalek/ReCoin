import { useState } from "react";
import { mediaUrl } from "./media";

// A real photo, or a panel of plastic flakes while the file is not there yet
export default function Photo({ photo, tone, onLoad }) {
  const [missing, setMissing] = useState(false);
  if (missing) return <div className={`photo flakes flakes-${tone}`} />;
  return <img className="photo" src={mediaUrl(photo.file)} alt={photo.alt} onLoad={onLoad} onError={() => setMissing(true)} />;
}
