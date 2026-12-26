// One still box that fades from slide to slide, like a presentation.
import { useEffect, useState } from "react";

const SLIDES = [
  ["dosa", "Masala Dosa", "Just say what you feel like", "“Something spicy under ₹300” is enough. No endless scrolling."],
  ["biryani", "Biryani", "Your allergies are checked for you", "Dishes listing your allergens never show up and cannot be ordered."],
  ["bhature", "Chole Puri", "Set your diet once", "Vegetarian, Jain, veg with egg or non-veg."],
  ["idli", "Idli Sambar", "You confirm every order", "See the dishes, total and address first. Nothing happens until you say yes."],
  ["jamun", "Gulab Jamun", "Follow it to your door", "Watch your order move from the kitchen to you."],
];
const SECONDS = 6;

export default function Slideshow() {
  const [current, setCurrent] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setTimeout(() => setCurrent((current + 1) % SLIDES.length), SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [current, paused]);

  return (
    <div className="slideshow" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}>
      {SLIDES.map(([file, dish, title, text], i) => (
        <div key={file} className={i === current ? "slide shown" : "slide"} aria-hidden={i !== current}
>
          <div className="caption">
            <h2>{title}</h2>
            <p>{text}</p>
          </div>
          <img src={`/slides/${file}.jpg`} alt={dish} />
        </div>
      ))}
      <div className="dots">
        {SLIDES.map(([file], i) => (
          <button key={file} aria-label={`Slide ${i + 1}`} aria-pressed={i === current} onClick={() => setCurrent(i)} />
        ))}
      </div>
    </div>
  );
}
