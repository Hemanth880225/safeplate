// A picture for a dish, chosen from its name. Emoji: free to use and nothing to download.
const ART = [
  [/biryani|rice/i, "🍛"], [/dosa|uttapam/i, "🫓"], [/idli|vada/i, "🍘"], [/paneer|curry|masala|dal/i, "🍲"],
  [/pizza/i, "🍕"], [/burger/i, "🍔"], [/noodle|manchurian|chowmein/i, "🍜"], [/roll|wrap|frankie/i, "🌯"],
  [/chicken|tikka|kebab|wings/i, "🍗"], [/fish|prawn/i, "🍤"], [/egg|omelette/i, "🍳"], [/salad/i, "🥗"],
  [/ice cream|kulfi/i, "🍨"], [/cake|brownie|pastry/i, "🍰"], [/jamun|rasmalai|halwa|custard|kheer/i, "🍮"],
  [/lassi|shake|juice|coffee|tea|chai/i, "🥤"], [/bhature|puri|naan|roti|paratha/i, "🫓"], [/chaat|samosa|bhel|pav/i, "🥟"],
];
const TINTS = ["#fde8d0", "#e3f3e6", "#fdeaea", "#eae8fb", "#fff3c4", "#e0f1f6"];

export function foodArt(name) {
  const icon = ART.find(([pattern]) => pattern.test(name))?.[1] ?? "🍽️";
  const tint = TINTS[[...name.split(" (")[0]].reduce((sum, c) => sum + c.charCodeAt(0), 0) % TINTS.length];
  return { icon, tint };
}
