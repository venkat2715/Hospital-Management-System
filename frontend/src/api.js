export async function api(path, method = "GET", body) {
  const token = sessionStorage.getItem("token");
  const res = await fetch("/api/" + path, {
    method,
    credentials: "omit",
    headers: { "Content-Type": "application/json", ...(token && { Authorization: "Token " + token }) },
    body: body && JSON.stringify(body),
  });
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new Error(data ? Object.values(data).flat().join(" ") : "Server error");
  return data;
}
