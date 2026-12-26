// Below the slideshow: dish shortcuts, then a menu the visitor can try.
import LiveMenu from "./LiveMenu.jsx";

const CRAVINGS = [
  ["dosa", "Dosa"], ["biryani", "Biryani"], ["bhature", "Chole Puri"], ["idli", "Idli"], ["jamun", "Gulab Jamun"],
];

export function Cravings({ onPick }) {
  return (
    <section className="cravings">
      <h2>What are you hungry for?</h2>
      <div>
        {CRAVINGS.map(([file, name]) => (
          <button key={file} onClick={onPick}>
            <img src={`/slides/${file}.jpg`} alt="" loading="lazy" />
            {name}
          </button>
        ))}
      </div>
    </section>
  );
}

export default function HomeSections({ onJoin }) {
  return (
    <>
      <Cravings onPick={onJoin} />
      <LiveMenu onJoin={onJoin} />
    </>
  );
}
