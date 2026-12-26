import { useEffect, useState } from "react";
import { api } from "./api";

const fields = ["name", "phone", "date_of_birth", "gender", "medical_history", "medicines"];

export default function Patients({ user }) {
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState("");

  const load = () =>
    api("patients/?search=" + encodeURIComponent(search))
      .then((d) => setRows(d.results))
      .catch((e) => setMessage(e.message));
  useEffect(() => { load(); }, [search]);

  async function run(action, done) {
    try { await action(); setMessage(done); load(); }
    catch (e) { setMessage(e.message); }
  }

  function add(e) {
    e.preventDefault();
    const form = e.target;
    run(async () => {
      await api("patients/", "POST", Object.fromEntries(new FormData(form)));
      form.reset();
    }, "Patient added");
  }

  return (
    <>
      <h2>Patients</h2>
      {user.role !== "doctor" && (
        <form onSubmit={add}>
          {fields.map((f) => (
            <label key={f}>
              {f.replaceAll("_", " ")}
              <input name={f} type={f === "date_of_birth" ? "date" : "text"}
                required={!f.startsWith("medi")} />
            </label>
          ))}
          <button>Add patient</button>
        </form>
      )}
      <p role="status">{message}</p>
      <input placeholder="Search by name or phone" value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="scroll">
        <table>
          <thead><tr>{fields.map((f) => <th key={f}>{f.replaceAll("_", " ")}</th>)}<th></th></tr></thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.id}>
                {fields.map((f) => <td key={f}>{p[f]}</td>)}
                <td>
                  {user.role !== "doctor" && (
                    <button onClick={() => window.confirm("Delete " + p.name + "?") &&
                      run(() => api(`patients/${p.id}/`, "DELETE"), "Patient deleted")}>Delete</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
