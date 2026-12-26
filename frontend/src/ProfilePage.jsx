import { useEffect, useState } from "react";
import { api } from "./api.js";
import { Avatar } from "./Header.jsx";
import { shrinkPhoto } from "./photo.js";
import ProfileFields, { toProfileBody } from "./ProfileFields.jsx";

export default function ProfilePage({ me, onMe }) {
  const [profile, setProfile] = useState(null);
  const [note, setNote] = useState("");

  // Runs once, when the page first appears.
  useEffect(() => {
    api("/api/profile").then(setProfile).catch((e) => setNote(e.message));
  }, []);

  const [name, setName] = useState(me.name);
  useEffect(() => setName(me.name), [me.name]); // it can arrive after the page opens

  async function changePhoto(image) {
    try {
      onMe(await api("/api/me", "PUT", { name, image }));
      setNote(image ? "Photo saved." : "Photo removed.");
    } catch (problem) {
      setNote(problem.message);
    }
  }

  async function pick(event) {
    const file = event.target.files[0];
    event.target.value = ""; // so the same file can be picked again
    if (!file) return;
    try {
      await changePhoto(await shrinkPhoto(file));
    } catch {
      setNote("That file is not a picture this browser can open.");
    }
  }

  async function save(event) {
    event.preventDefault();
    try {
      setProfile(await api("/api/profile", "PUT", toProfileBody(profile)));
      onMe(await api("/api/me", "PUT", { name, image: me.image }));
      setNote("Saved.");
    } catch (problem) {
      setNote(problem.message);
    }
  }

  if (!profile) return <main className="card">{note || "Loading..."}</main>;

  return (
    <main className="profile-page">
      {/* Left: who you are. Only the photo can be changed here. */}
      <aside className="card who">
        <Avatar photo={me.image} large />
        <h2>{me.name || "My profile"}</h2>
        <small>{profile.email}</small>
        <div className="photo-actions">
          <label className="file">
            {me.image ? "Change photo" : "Add photo"}
            <input type="file" accept="image/*" onChange={pick} />
          </label>
          {me.image && <button type="button" className="link" onClick={() => changePhoto(null)}>Remove</button>}
        </div>
      </aside>

      {/* Right: everything you can edit. */}
      <section className="card">
        <h2>Your details</h2>
        <form onSubmit={save}>
          <label>
            Name
            <input value={name} maxLength={60} autoComplete="name"
              onChange={(e) => { setName(e.target.value); setNote(""); }} />
          </label>
          <ProfileFields profile={profile} onChange={(p) => { setProfile(p); setNote(""); }} />
          {note && <p role="status">{note}</p>}
          <button className="primary">Save</button>
        </form>
      </section>
    </main>
  );
}
