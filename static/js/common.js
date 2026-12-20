const csrfToken = () =>
  document.querySelector('meta[name="csrf-token"]')?.content || "";
async function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-CSRFToken", csrfToken());
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  return fetch(url, { ...options, headers, credentials: "same-origin" });
}
async function logoutAdmin() {
  await apiFetch("/api/logout", { method: "POST" });
  location.href = "/admin/login";
}
function escapeHtml(v) {
  return String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}
