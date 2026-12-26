import { useEffect, useState } from "react";
import { api } from "./api";

export default function Doctors({ user }) {
  const [rows, setRows] = useState([]);
  const [message, setMessage] = useState("");
  const load = () => api("doctors/").then((d) => setRows(d.results)).catch((e) => setMessage(e.message));
  useEffect(() => { load(); }, []);

  async function add(e) {
    e.preventDefault();
    const form = e.target;
    try {
      await api("doctors/", "POST", Object.fromEntries(new FormData(form)));
      form.reset();
      setMessage("Doctor added");
      load();
    } catch (err) { setMessage(err.message); }
  }

  return (
    <>
      <h2>Doctors</h2>
      {user.role === "admin" ? (
        <form onSubmit={add}>
          <label>Username<input name="username" required /></label>
          <label>Password<input name="password" type="password" autoComplete="new-password" required /></label>
          <label>Specialization<input name="specialization" required /></label>
          <label>Fee<input name="fee" type="number" min="0" required /></label>
          <button>Add doctor</button>
        </form>
      ) : <p>Only an admin can add doctors.</p>}
      <p role="status">{message}</p>
      <div className="scroll">
        <table>
          <thead><tr><th>Name</th><th>Specialization</th><th>Fee</th></tr></thead>
          <tbody>
            {rows.map((d) => (
              <tr key={d.id}><td>{d.name}</td><td>{d.specialization}</td><td>{d.fee}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
