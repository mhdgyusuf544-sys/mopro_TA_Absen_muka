document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.currentTarget);
  const box = document.getElementById("login-error");
  box.classList.add("d-none");
  try {
    const r = await apiFetch("/api/login", {
      method: "POST",
      body: JSON.stringify({
        username: f.get("username"),
        password: f.get("password"),
      }),
    });
    const d = await r.json();
    if (!r.ok) throw Error(d.error || "Login gagal.");
    location.href = "/admin";
  } catch (err) {
    box.textContent = err.message;
    box.classList.remove("d-none");
  }
});
