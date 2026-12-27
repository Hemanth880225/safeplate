// A short, factual page about SafePlate. Open to everyone.

const FACTS = [
  ["7 allergens checked", "Dairy, peanut, tree nuts, gluten, soy, egg and shellfish."],
  ["6 cities", "Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune."],
  ["Asks before ordering", "You see the dishes and the total, then say yes or no."],
];

const QUESTIONS = [
  ["If a dish is marked safe, is it guaranteed?",
    "No. The check uses the allergens each restaurant lists. For a severe allergy, also tell the restaurant."],
  ["Is real food delivered?",
    "No. This is a student project for the India AI Open competition. The restaurants and dishes are sample data, and nothing is paid for."],
  ["Can I order from another AI assistant?",
    "That is what the project is built around: SafePlate has an MCP server at /mcp that an assistant can connect to with your token."],
];

export default function AboutPage({ loggedIn, go }) {
  return (
    <main className="page about-page">
      <section className="intro">
        <div>
          <h1>Ordering food without <em>reading every label</em></h1>
          <p>Say what you feel like eating. SafePlate leaves out dishes that list your allergens or do not fit your diet.</p>
          <button className="primary" onClick={() => go(loggedIn ? "/chat" : "/register")}>
            {loggedIn ? "Ask Genie" : "Create account"}
          </button>
        </div>
        <img src="/slides/bhature.jpg" alt="A plate of chole puri" />
      </section>

      <ul className="facts-row">
        {FACTS.map(([title, text]) => <li key={title}><h2>{title}</h2><p>{text}</p></li>)}
      </ul>

      <section className="split-text">
        <h2>Why it works this way</h2>
        <p>The assistant is good at understanding a sentence like "something spicy under ₹300". It can also be wrong. So it does not decide what is safe: ordinary code checks allergies, diet and prices, and an order is placed only after a preview that you agree to.</p>
      </section>

      <section className="split-text">
        <h2>Common questions</h2>
        <div>
          {QUESTIONS.map(([question, answer]) => (
            <details key={question}><summary>{question}</summary><p>{answer}</p></details>
          ))}
        </div>
      </section>
      <p className="credits">
        <small>Photos are from Pexels and Wikimedia Commons. <a href="/dishes/README.txt">Dish photo credits</a> · <a href="/places/README.txt">Restaurant picture credits</a></small>
      </p>
    </main>
  );
}
