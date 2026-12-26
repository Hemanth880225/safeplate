// Below the slideshow: dish shortcuts, then a menu the visitor can try.
import LiveMenu from "./LiveMenu.jsx";

const CRAVINGS = [
  ["dosa", "Dosa"], ["biryani", "Biryani"], ["bhature", "Chole Puri"], ["idli", "Idli"], ["jamun", "Gulab Jamun"],
];

export default function HomeSections({ onJoin }) {
  return (
    <>
      <section className="cravings">
        <h2>What are you hungry for?</h2>
        <div>
          {CRAVINGS.map(([file, name]) => (
            <button key={file} onClick={onJoin}>
              <img src={`/slides/${file}.jpg`} alt="" loading="lazy" />
              {name}
            </button>
          ))}
        </div>
      </section>
      <LiveMenu onJoin={onJoin} />
    </>
  );
}
