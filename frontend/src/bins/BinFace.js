import { forwardRef } from "react";
import { look } from "./categories";

const MOUTHS = { idle: "M7 4 Q20 11 33 4", curious: "M12 6 Q20 11 28 6", happy: "M5 2 Q20 7 35 2 Q32 21 20 21 Q8 21 5 2Z", yum: "M9 4 Q20 9 31 4 Q29 17 20 17 Q11 17 9 4Z" };

// The face of a bin: two glossy eyes and a mouth. BinPicker moves the pupils.
// mood: idle, curious (cursor over the bin), happy (chosen), yum (its waste was just declared)
const BinFace = forwardRef(function BinFace({ name, mood, index }, ref) {
  const open = mood === "happy" || mood === "yum";
  return (
    <i ref={ref} className="face" data-mood={mood} aria-hidden="true" style={{ "--bin": look(name).color, "--blink": `${-1.7 * index}s` }}>
      {["left", "right"].map((side) => (
        <i key={side} className="eye"><i className="pupil" /><i className="lid lid-top" /><i className="lid lid-bottom" /></i>
      ))}
      <i className="cheek" /><i className="cheek" />
      <svg className="mouth" viewBox="0 0 40 24">
        <path d={MOUTHS[mood]} fill={open ? "#3a1210" : "none"} stroke={open ? "none" : "#16191b"} strokeWidth="3" strokeLinecap="round" />
        {open && <ellipse cx="20" cy={mood === "yum" ? 15.5 : 18} rx="7" ry="3.6" fill="#ee7f77" />}
      </svg>
    </i>
  );
});

export default BinFace;
