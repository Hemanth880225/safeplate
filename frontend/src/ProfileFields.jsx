// Diet, allergies and place, picked by tapping. No typing of allergen names.

const DIETS = [
  ["veg", "Vegetarian"],
  ["jain", "Jain"],
  ["eggetarian", "Veg + egg"],
  ["nonveg", "Non-veg"],
];

const ALLERGENS = [
  ["dairy", "Dairy", "milk, paneer, curd"],
  ["peanut", "Peanut", "groundnut"],
  ["tree_nut", "Tree nuts", "cashew, almond"],
  ["gluten", "Gluten", "wheat, maida"],
  ["soy", "Soy", "soya chunks, tofu"],
  ["egg", "Egg", "omelette, mayonnaise"],
  ["shellfish", "Shellfish", "prawn, crab"],
];

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

export const EMPTY_PROFILE = { diet: "veg", allergens: [], city: "Bengaluru", address: "", budget: "" };

// What the server expects: an empty budget means "no budget".
export function toProfileBody({ diet, allergens, city, address, budget }) {
  return { diet, allergens, city, address, budget: budget ? Number(budget) : null };
}

export default function ProfileFields({ profile, onChange }) {
  const set = (name, value) => onChange({ ...profile, [name]: value });

  function toggle(allergen) {
    const has = profile.allergens.includes(allergen);
    set("allergens", has ? profile.allergens.filter((a) => a !== allergen) : [...profile.allergens, allergen]);
  }

  return (
    <>
      <fieldset>
        <legend>I eat</legend>
        <div className="chips">
          {DIETS.map(([value, label]) => (
            <button type="button" key={value} aria-pressed={profile.diet === value}
              onClick={() => set("diet", value)}>
              {label}
            </button>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>I am allergic to (tap all that apply)</legend>
        <div className="chips">
          {ALLERGENS.map(([value, label, examples]) => (
            <button type="button" key={value} className="allergy"
              aria-pressed={profile.allergens.includes(value)} onClick={() => toggle(value)}>
              {label}
              <small>{examples}</small>
            </button>
          ))}
        </div>
      </fieldset>
      <label>
        City
        <select value={profile.city} onChange={(e) => set("city", e.target.value)}>
          {CITIES.map((city) => <option key={city}>{city}</option>)}
        </select>
      </label>
      <label>
        Delivery address
        <input value={profile.address} maxLength={300} onChange={(e) => set("address", e.target.value)} />
      </label>
      <label>
        Usual budget in ₹ (optional)
        <input type="number" min="1" value={profile.budget ?? ""} onChange={(e) => set("budget", e.target.value)} />
      </label>
    </>
  );
}
