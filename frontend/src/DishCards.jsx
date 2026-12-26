// Dishes from the menu or from Genie, with what matters for safety on each card.
// Sizes of one dish (Regular, Large, Combo, Special) share a card. The data keeps them as
// separate dishes, each with its own price, so only the screen groups them.
import { useState } from "react";
import { dishPhoto } from "./dishPhoto.js";
import { foodArt } from "./foodArt.js";

const VEG_LABEL = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" };
const readable = (allergen) => allergen.replace("_", " ");
const SIZE = / \((Regular|Large|Combo|Special)\)$/;

function groupSizes(dishes) {
  const groups = new Map();
  for (const dish of dishes) {
    const name = dish.name.replace(SIZE, "");
    const key = `${dish.restaurant_name}|${name}|${dish.veg_type}`;
    if (!groups.has(key)) groups.set(key, { key, name, sizes: [] });
    groups.get(key).sizes.push({ ...dish, size: dish.name.match(SIZE)?.[1] ?? "Regular" });
  }
  for (const group of groups.values()) group.sizes.sort((a, b) => a.price - b.price);
  return [...groups.values()];
}

export default function DishCards({ dishes, avoid, onAdd }) {
  return (
    <div className="dishes">
      {groupSizes(dishes).map((group) => <DishCard key={group.key} {...group} avoid={avoid} onAdd={onAdd} />)}
    </div>
  );
}

function DishCard({ name, sizes, avoid, onAdd }) {
  const [picked, setPicked] = useState(null);
  const dish = sizes.find((size) => size.dish_id === picked) ?? sizes[0]; // the cheapest to begin with
  // The data has some same-named dishes twice; the spice level tells those apart.
  const spiceTells = (one) => sizes.some((other) => other.size === one.size && other.spice !== one.spice);

  return (
    <article className="dish">
      <DishPicture name={name} />
      <h3>
        <span className={`veg-mark ${dish.veg_type}`} role="img" aria-label={VEG_LABEL[dish.veg_type]} />
        {name}
      </h3>
      <small>{dish.restaurant_name}</small>
      <p className="facts">★ {dish.rating} · {dish.eta_minutes} min · {dish.spice} spice</p>
      <p className="badges">
        {avoid.map((a) => <span key={a} className="safe">✓ No {readable(a)} listed</span>)}
        {dish.allergens.map((a) => <span key={a}>Has {readable(a)}</span>)}
      </p>
      {sizes.length > 1 ? (
        <div className="sizes" role="group" aria-label={`Size of ${name}`}>
          {sizes.map((size) => (
            <button key={size.dish_id} aria-pressed={size.dish_id === dish.dish_id}
              onClick={() => setPicked(size.dish_id)}>
              {size.size}{spiceTells(size) && `, ${size.spice}`} ₹{size.price}
            </button>
          ))}
        </div>
      ) : (
        dish.size !== "Regular" && <small>{dish.size}</small>
      )}
      <div className="buy">
        <strong>₹{dish.price}</strong>
        <button onClick={() => onAdd(dish)}>Add +</button>
      </div>
    </article>
  );
}

function DishPicture({ name }) {
  const photo = dishPhoto(name);
  if (photo) return <img className="art" src={photo} alt="" loading="lazy" />;
  const { icon, tint } = foodArt(name);
  return <div className="art" style={{ background: tint }} aria-hidden="true">{icon}</div>;
}
