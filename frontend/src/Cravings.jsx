// A row of dish photos; picking one takes you towards ordering.
const CRAVINGS = [
  ["dosa", "Dosa"], ["biryani", "Biryani"], ["bhature", "Chole Puri"], ["idli", "Idli"], ["jamun", "Gulab Jamun"],
];

export default function Cravings({ onPick }) {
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
