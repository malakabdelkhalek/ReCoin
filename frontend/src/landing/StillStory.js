import { frameUrl } from "./journeyFrames";

const STEPS = [["a", 0], ["c", 16], ["e", 1]];

// The can, crushed, then a Coin. step: 0, 1 or 2. For the introduction, and for people who asked for less motion
export default function StillStory({ step }) {
  return STEPS.map(([part, n], i) => (
    <img key={part} className="still-story" src={frameUrl(part, n)} alt="" data-on={i === step} />
  ));
}
