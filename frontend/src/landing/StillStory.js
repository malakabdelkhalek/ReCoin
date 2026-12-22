const picture = (name) => `${process.env.PUBLIC_URL}/models/still/${name}.webp`;

// The box, the flakes and the Coin as pictures, for devices that can't draw in 3D. step: 0, 1 or 2
export default function StillStory({ step }) {
  return ["box", "flakes", "coin"].map((name, i) => (
    <img key={name} className="still-story" src={picture(name)} alt="" data-on={i === step} />
  ));
}
