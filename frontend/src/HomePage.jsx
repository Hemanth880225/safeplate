// What visitors see before logging in.
import Logo from "./Logo.jsx";
import Slideshow from "./Slideshow.jsx";
import Cravings from "./Cravings.jsx";

export default function HomePage({ onStart }) {
  return (
    <div className="home">
      <header>
        <Logo />
        <button onClick={() => onStart("login")}>Log in</button>
      </header>

      <main>
        <Slideshow />
        <div className="start">
          <p>Food ordering by chat, in Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.</p>
          <button className="primary" onClick={() => onStart("signup")}>Create account</button>
        </div>
        <Cravings onPick={() => onStart("signup")} />
        <section className="about">
          <h2>About SafePlate</h2>
          <div>
            <p>Ordering food with an allergy means reading every dish carefully. SafePlate does that first pass for you: you say what you feel like, and dishes listing your allergens are left out.</p>
            <p>The assistant understands your words, but it does not decide what is safe. Ordinary code checks allergies, diet and prices, and nothing is ordered until you say yes.</p>
            <p>This is a student project built for the India AI Open competition. The restaurants and dishes are sample data, and no real food is delivered or paid for.</p>
          </div>
        </section>
      </main>

      <footer>
        Allergy checks use the allergens each restaurant lists. For a severe allergy, also tell the restaurant.
      </footer>
    </div>
  );
}
