// What visitors see before logging in.

const FEATURES = [
  ["🛡️", "Allergies are blocked", "Dishes listing your allergens are never shown or ordered. The app checks this itself, not just the AI."],
  ["🥗", "Your diet, every time", "Vegetarian, Jain, veg with egg or non-veg. Set it once."],
  ["✅", "Nothing without your yes", "You see the items, total and address first. No order is placed until you confirm."],
];

const STEPS = [
  ["Tell us what you avoid", "Tap your diet and allergies when you sign up."],
  ["Say what you feel like", "“Something spicy under ₹300”, in your own words."],
  ["Check and confirm", "Read the preview, say yes, and follow your order."],
];

export default function HomePage({ onStart }) {
  return (
    <div className="home">
      <header>
        <span className="brand">🍽️ SafePlate</span>
        <button onClick={() => onStart("login")}>Log in</button>
      </header>

      <section className="hero">
        <div>
          <h1>Order food that is right for <em>you</em></h1>
          <p>Chat to order. Your allergies and diet stay respected, and you confirm before anything is placed.</p>
          <div className="actions">
            <button className="primary" onClick={() => onStart("signup")}>Create free account</button>
            <button onClick={() => onStart("login")}>I have an account</button>
          </div>
          <p className="muted">Bengaluru · Mumbai · Delhi · Hyderabad · Chennai · Pune</p>
        </div>
        <div className="card sample" aria-label="Example conversation">
          <p className="message me">Something spicy under ₹300, no peanuts</p>
          <p className="message step">Searching restaurants</p>
          <p className="message">Mysore Masala Dosa, ₹272, about 20 minutes. Shall I add it?</p>
          <p className="message me">Yes, add it</p>
          <p className="message">Total ₹272. Reply yes to place the order.</p>
        </div>
      </section>

      <section className="features">
        {FEATURES.map(([icon, title, text]) => (
          <article key={title} className="card">
            <span className="icon" aria-hidden="true">{icon}</span>
            <h2>{title}</h2>
            <p>{text}</p>
          </article>
        ))}
      </section>

      <section className="steps">
        <h2>How it works</h2>
        <ol>
          {STEPS.map(([title, text]) => (
            <li key={title}><strong>{title}</strong><span>{text}</span></li>
          ))}
        </ol>
      </section>

      <footer className="muted">
        Allergy checks rely on the allergens restaurants list. For a severe allergy, also tell the restaurant.
      </footer>
    </div>
  );
}
