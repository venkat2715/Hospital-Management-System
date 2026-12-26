import { useEffect, useState } from "react";
import { api } from "./api";

export default function Appointments({ user }) {
  const [rows, setRows] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [message, setMessage] = useState("");

  const load = () => api("appointments/").then((d) => setRows(d.results)).catch((e) => setMessage(e.message));
  useEffect(() => {
    load();
    api("doctors/").then((d) => setDoctors(d.results)).catch((e) => setMessage(e.message));
  }, []);

  async function book(e) {
    e.preventDefault();
    const { phone, doctor, time } = Object.fromEntries(new FormData(e.target));
    try {
      const found = await api("patients/?search=" + encodeURIComponent(phone));
      const patient = found.results.find((p) => p.phone === phone);
      if (!patient) throw new Error("No patient with that phone number");
      await api("appointments/", "POST", { patient: patient.id, doctor, start_time: new Date(time).toISOString() });
      setMessage("Appointment booked");
      load();
    } catch (err) { setMessage(err.message); }
  }

  async function cancel(id) {
    try { await api(`appointments/${id}/cancel/`, "POST"); setMessage("Cancelled"); load(); }
    catch (e) { setMessage(e.message); }
  }

  return (
    <>
      <h2>Appointments</h2>
      {user.role !== "doctor" && (
        <form onSubmit={book}>
          <input name="phone" placeholder="Patient phone" required />
          <select name="doctor" required>
            <option value="">Choose doctor</option>
            {doctors.map((d) => <option key={d.id} value={d.id}>{d.name} - {d.specialization}</option>)}
          </select>
          <input name="time" type="datetime-local" step="1800" required />
          <button>Book</button>
        </form>
      )}
      <p role="status">{message}</p>
      <div className="scroll">
        <table>
          <thead><tr><th>Patient</th><th>Doctor</th><th>Time</th><th>Status</th><th></th></tr></thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.id}>
                <td>{a.patient_name}</td><td>{a.doctor_name}</td>
                <td>{new Date(a.start_time).toLocaleString()}</td><td>{a.status}</td>
                <td>{user.role !== "doctor" && a.status === "booked" && <button onClick={() => cancel(a.id)}>Cancel</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
