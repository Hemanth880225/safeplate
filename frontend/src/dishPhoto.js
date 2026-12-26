// A photo for a dish, chosen from its name. It shows the kind of dish, not this restaurant's plate.
// A dish without a photo keeps the emoji picture from foodArt.js. Credits: public/dishes/README.txt.

const OWN = new Set([
  "bhel-puri",
  "dabeli",
  "lemon-rice",
  "rasmalai",
  "rava-upma",
  "sprouts-chaat",
  "kadai-paneer",
  "veg-hakka-noodles",
  "aloo-paratha",
  "butter-chicken",
  "chettinad-chicken",
  "chicken-kathi-roll",
  "chilli-paneer",
  "chocolate-brownie",
  "crab-masala",
  "dal-makhani",
  "egg-biryani",
  "egg-fried-rice",
  "fish-fry",
  "fruit-custard",
  "grilled-chicken-bowl",
  "jeera-rice",
  "kung-pao-chicken",
  "medu-vada",
  "millet-khichdi",
  "mutton-biryani",
  "paneer-biryani",
  "paneer-butter-masala",
  "paneer-tikka-salad",
  "pani-puri",
  "pav-bhaji",
  "peanut-chikki",
  "prawn-curry",
  "quinoa-salad",
  "rogan-josh",
  "schezwan-fried-rice",
  "vada-pav",
  "veg-dum-biryani",
  "veg-manchurian",
  "veg-thali",
]);

// These reuse a photo the home page already has.
const SHARED = {
  "masala-dosa": "dosa",
  "mysore-masala-dosa": "dosa",
  "hyderabadi-chicken-biryani": "biryani",
  "chole-bhature": "bhature",
  "idli-sambar": "idli",
  "gulab-jamun": "jamun",
};

export function dishPhoto(name) {
  // "Peanut Chikki (Large)" -> "peanut-chikki"
  const key = name.split(" (")[0].toLowerCase().replaceAll(" ", "-");
  if (OWN.has(key)) return `/dishes/${key}.jpg`;
  return SHARED[key] ? `/slides/${SHARED[key]}.jpg` : null;
}
