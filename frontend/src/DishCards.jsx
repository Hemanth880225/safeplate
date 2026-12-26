// Dishes Genie found, with what matters for safety on each card.

import { foodArt } from "./foodArt.js";

const VEG_LABEL = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" };
const readable = (allergen) => allergen.replace("_", " ");

export default function DishCards({ dishes, avoid, onAdd }) {
  return (
    <div className="dishes">
      {dishes.map((dish) => (
        <article key={dish.dish_id} className="dish">
          <div className="art" style={{ background: foodArt(dish.name).tint }} aria-hidden="true">
            {foodArt(dish.name).icon}
          </div>
          <h3>
            <span className={`veg-mark ${dish.veg_type}`} role="img" aria-label={VEG_LABEL[dish.veg_type]} />
            {dish.name}
          </h3>
          <small>{dish.restaurant_name}</small>
          <p className="facts">★ {dish.rating} · {dish.eta_minutes} min · {dish.spice} spice</p>
          <p className="badges">
            {avoid.map((a) => <span key={a} className="safe">✓ No {readable(a)} listed</span>)}
            {dish.allergens.map((a) => <span key={a}>Has {readable(a)}</span>)}
          </p>
          <div className="buy">
            <strong>₹{dish.price}</strong>
            <button onClick={() => onAdd(dish)}>Add +</button>
          </div>
        </article>
      ))}
    </div>
  );
}
