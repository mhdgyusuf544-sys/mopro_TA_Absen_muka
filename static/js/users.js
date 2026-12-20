let enrollStream = null,
  samples = [],
  editing = null,
  renewing = false,
  allUsers = [];
const modal = () =>
  bootstrap.Modal.getOrCreateInstance(document.getElementById("user-modal"));
async function loadUsers() {
  const box = document.getElementById("users-error");
  try {
    const r = await apiFetch("/api/users");
    const d = await r.json();
    if (!r.ok) throw Error(d.error);
    allUsers = d.users;
    renderUsers(allUsers);
    box.classList.add("d-none");
  } catch (e) {
    box.textContent = e.message;
    box.classList.remove("d-none");
  }
}
function renderUsers(rows) {
  document.getElementById("users-table").innerHTML =
    rows
      .map(
        (u) =>
          `<tr><td class="fw-semibold">${escapeHtml(u.full_name)}</td><td>${escapeHtml(u.student_id)}</td><td>${escapeHtml(u.class_name)}</td><td>${escapeHtml(u.email || "—")}</td><td class="text-nowrap"><button class="btn btn-sm btn-outline-primary me-1" onclick="editUser(${u.id})"><i class="bi bi-pencil"></i></button><button class="btn btn-sm btn-outline-success me-1" onclick="renewFace(${u.id})"><i class="bi bi-camera"></i></button><button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${u.id})"><i class="bi bi-trash"></i></button></td></tr>`,
      )
      .join("") ||
    '<tr><td colspan="5" class="text-center text-secondary py-4">Belum ada pengguna terdaftar.</td></tr>';
}
document
  .getElementById("user-search")
  .addEventListener("input", (e) =>
    renderUsers(
      allUsers.filter((u) =>
        [u.full_name, u.student_id, u.class_name]
          .join(" ")
          .toLowerCase()
          .includes(e.target.value.toLowerCase()),
      ),
    ),
  );
function newUser() {
  editing = null;
  renewing = false;
  samples = [];
  document.getElementById("user-form").reset();
  document.getElementById("modal-title").textContent = "Daftarkan pengguna";
  document.querySelector("[name=student_id]").disabled = false;
  document.getElementById("capture-section").classList.remove("d-none");
  document.getElementById("save-user").classList.remove("d-none");
  renderSamples();
  setTimeout(startEnrollCamera, 250);
}
async function startEnrollCamera() {
  const v = document.getElementById("enroll-video");
  try {
    enrollStream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: "user",
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
      audio: false,
    });
    v.srcObject = enrollStream;
    const updateEnrollRatio = () => {
      if (v.videoWidth && v.videoHeight) {
        const parent = v.closest(".enroll-camera");
        if (parent) {
          parent.style.aspectRatio = `${v.videoWidth} / ${v.videoHeight}`;
        }
      }
    };
    v.addEventListener("loadedmetadata", updateEnrollRatio);
    v.addEventListener("canplay", updateEnrollRatio);
    updateEnrollRatio();
    document.getElementById("enroll-camera-message").textContent =
      "Kamera aktif — posisikan wajah dengan pencahayaan cukup.";
  } catch (e) {
    document.getElementById("enroll-camera-message").textContent =
      "Kamera gagal dibuka. Berikan izin kamera browser.";
  }
}
function stopEnroll() {
  enrollStream?.getTracks().forEach((t) => t.stop());
  enrollStream = null;
}
function renderSamples() {
  document.getElementById("sample-count").textContent = `${samples.length} / 3`;
  document.getElementById("sample-thumbs").innerHTML = samples
    .map(
      (s, i) =>
        `<div class="sample-thumb"><img src="${s}"><span>${i + 1}</span></div>`,
    )
    .join("");
}
document.getElementById("capture-btn").addEventListener("click", () => {
  const v = document.getElementById("enroll-video");
  if (!v.videoWidth || samples.length >= 8) return;
  const c = document.createElement("canvas");
  c.width = v.videoWidth;
  c.height = v.videoHeight;
  c.getContext("2d").drawImage(v, 0, 0);
  samples.push(c.toDataURL("image/jpeg", 0.82));
  renderSamples();
});
document.getElementById("user-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const alert = document.getElementById("enroll-alert");
  alert.classList.add("d-none");
  const form = new FormData(e.currentTarget),
    body = {
      full_name: form.get("full_name"),
      student_id: form.get("student_id"),
      class_name: form.get("class_name"),
      email: form.get("email"),
      consent: document.getElementById("consent").checked,
    };
  try {
    let r;
    if (renewing) {
      body.samples = samples;
      r = await apiFetch(`/api/users/${editing.id}/face`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    } else if (editing) {
      r = await apiFetch(`/api/users/${editing.id}`, {
        method: "PUT",
        body: JSON.stringify(body),
      });
    } else {
      body.samples = samples;
      r = await apiFetch("/api/users", {
        method: "POST",
        body: JSON.stringify(body),
      });
    }
    const d = await r.json();
    if (!r.ok) throw Error(d.error);
    modal().hide();
    await loadUsers();
  } catch (err) {
    alert.textContent = err.message;
    alert.classList.remove("d-none");
  }
});
async function editUser(id) {
  const u = allUsers.find((x) => x.id === id);
  editing = u;
  samples = [];
  document.getElementById("user-form").reset();
  const f = document.getElementById("user-form");
  for (const k of ["full_name", "student_id", "class_name", "email"])
    f.elements[k].value = u[k] || "";
  f.elements.student_id.disabled = true;
  document.getElementById("modal-title").textContent = "Ubah data pengguna";
  document.getElementById("capture-section").classList.add("d-none");
  document.getElementById("save-user").classList.remove("d-none");
  document.getElementById("consent").checked = true;
  modal().show();
}
async function renewFace(id) {
  const u = allUsers.find((x) => x.id === id);
  newUser();
  editing = { id, ...u };
  renewing = true;
  document.getElementById("modal-title").textContent = "Daftarkan ulang wajah";
  document.getElementById("user-form").elements.full_name.value = u.full_name;
  document.getElementById("user-form").elements.student_id.value = u.student_id;
  document.getElementById("user-form").elements.student_id.disabled = true;
  document.getElementById("user-form").elements.class_name.value = u.class_name;
  document.getElementById("user-form").elements.email.value = u.email || "";
  document.getElementById("consent").checked = true;
  document.getElementById("user-form").elements.full_name.disabled = true;
  document.getElementById("user-form").elements.class_name.disabled = true;
  document.getElementById("user-form").elements.email.disabled = true;
  modal().show();
}
async function deleteUser(id) {
  const u = allUsers.find((x) => x.id === id);
  if (
    !confirm(
      `Hapus ${u.full_name} dan seluruh data biometrik serta absensinya?`,
    )
  )
    return;
  try {
    const r = await apiFetch(`/api/users/${id}`, { method: "DELETE" });
    if (!r.ok) throw Error("Gagal menghapus.");
    await loadUsers();
  } catch (e) {
    alert(e.message);
  }
}
document
  .getElementById("user-modal")
  .addEventListener("hidden.bs.modal", () => {
    stopEnroll();
    document
      .getElementById("user-form")
      .querySelectorAll("input")
      .forEach((x) => (x.disabled = false));
    editing = null;
    renewing = false;
  });
loadUsers();
