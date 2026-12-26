// Visitors try the safety rules on real dishes before signing up.
import { useState } from "react";
import menu from "./menuSample.json";

const DIETS = [["nonveg", "Everything"], ["eggetarian", "Veg + egg"], ["veg", "Vegetarian"], ["jain", "Jain"]];
const ALLERGENS = ["dairy", "gluten", "peanut", "tree_nut", "egg", "soy", "shellfish"];
const readable = (allergen) => allergen.replace("_", " ");

// The same rules as backend/app/services/safety.py. This only previews them: the server decides.
function problemWith(dish, diet, avoid) {
  const clashes = dish.allergens.filter((a) => avoid.includes(a));
  if (clashes.length) return `has ${clashes.map(readable).join(", ")}`;
  const fits = {
    nonveg: true,
    eggetarian: dish.veg !== "nonveg",
    veg: dish.veg === "veg",
    jain: dish.veg === "veg" && dish.jain,
  }[diet];
  return fits ? null : `not ${diet === "jain" ? "Jain" : "for your diet"}`;
}

export default function LiveMenu({ onJoin }) {
  const [city, setCity] = useState("Bengaluru");
  const [diet, setDiet] = useState("nonveg");
  const [avoid, setAvoid] = useState([]);

  const restaurants = menu[city];
  const dishes = restaurants.flatMap((r) => r.dishes);
  const safe = dishes.filter((d) => !problemWith(d, diet, avoid)).length;
  const toggle = (a) => setAvoid(avoid.includes(a) ? avoid.filter((x) => x !== a) : [...avoid, a]);

  return (
    <section className="live">
      <h2>What can't you eat?</h2>
      <p>Tap it and watch the menu change.</p>

      <div className="chips" role="group" aria-label="Allergies">
        {ALLERGENS.map((a) => (
          <button key={a} aria-pressed={avoid.includes(a)} onClick={() => toggle(a)}>No {readable(a)}</button>
        ))}
      </div>
      <div className="chips" role="group" aria-label="Diet">
        {DIETS.map(([value, label]) => (
          <button key={value} aria-pressed={diet === value} onClick={() => setDiet(value)}>{label}</button>
        ))}
      </div>

      <div className="cities" role="group" aria-label="City">
        {Object.keys(menu).map((name) => (
          <button key={name} aria-pressed={city === name} onClick={() => setCity(name)}>{name}</button>
        ))}
      </div>

      <div className="boards">
        {restaurants.map((r) => (
          <article key={r.name}>
            <header>
              <h3>{r.name}</h3>
              <span>★ {r.rating}</span>
              <small>{r.cuisine}</small>
            </header>
            <ul>
              {r.dishes.map((d) => {
                const problem = problemWith(d, diet, avoid);
                return (
                  <li key={d.name} className={problem ? "blocked" : ""}>
                    <span className={`veg-mark ${d.veg}`} role="img" aria-label={d.veg} />
                    <span className="name">{d.name}</span>
                    <span className="price">₹{d.price}</span>
                    {problem && <em>{problem}</em>}
                  </li>
                );
              })}
            </ul>
          </article>
        ))}
      </div>

      <div className="verdict">
        <p aria-live="polite"><strong>{safe} of {dishes.length}</strong> dishes here are safe for you.</p>
        <button onClick={onJoin}>Order from these</button>
      </div>
    </section>
  );
}
