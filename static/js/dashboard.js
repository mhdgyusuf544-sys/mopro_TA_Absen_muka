async function loadChart() {
  try {
    const r = await apiFetch("/api/stats");
    const d = await r.json();
    new Chart(document.getElementById("attendance-chart"), {
      type: "bar",
      data: {
        labels: d.labels,
        datasets: [
          {
            label: "Hadir",
            data: d.hadir,
            backgroundColor: "#1dba78",
            borderRadius: 7,
          },
          {
            label: "Terlambat",
            data: d.terlambat,
            backgroundColor: "#f2b44d",
            borderRadius: 7,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { position: "bottom" } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, ticks: { precision: 0 } },
        },
      },
    });
  } catch (e) {}
}
loadChart();
const settingsForm = document.getElementById("settings-form");
const startInput = settingsForm.elements.start_time,
  lateInput = settingsForm.elements.late_time,
  gapInput = document.getElementById("gap-minutes");
const timeMinutes = (value) => {
  if (!value) return null;
  const [h, m] = value.split(":").map(Number);
  return h * 60 + m;
};
const timeString = (minutes) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
function setGapFromTimes() {
  const start = timeMinutes(startInput.value),
    late = timeMinutes(lateInput.value);
  if (start === null || late === null) return;
  const gap = late - start;
  gapInput.value = gap >= 1 ? gap : "";
}
function setLateFromGap() {
  const start = timeMinutes(startInput.value),
    gap = Number(gapInput.value);
  if (start === null || !Number.isInteger(gap) || gap < 1) return;
  const late = start + gap;
  if (late >= 1440) {
    document.getElementById("settings-message").textContent =
      "Batas terlambat harus masih di hari yang sama.";
    document.getElementById("settings-message").className =
      "small mb-2 text-danger";
    return;
  }
  lateInput.value = timeString(late);
}
startInput.addEventListener("input", setLateFromGap);
gapInput.addEventListener("input", setLateFromGap);
lateInput.addEventListener("input", setGapFromTimes);
setGapFromTimes();
settingsForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const m = document.getElementById("settings-message");
  try {
    const r = await apiFetch("/api/settings", {
      method: "PUT",
      body: JSON.stringify({
        start_time: startInput.value,
        late_time: lateInput.value,
        gap_minutes: gapInput.value,
      }),
    });
    const d = await r.json();
    if (!r.ok) throw Error(d.error);
    lateInput.value = d.late_time;
    gapInput.value = d.gap_minutes;
    m.textContent = `Pengaturan tersimpan. Batas terlambat ${d.late_time} (${d.gap_minutes} menit setelah jam masuk).`;
    m.className = "small mb-2 text-success";
  } catch (err) {
    m.textContent = err.message || "Gagal menyimpan.";
    m.className = "small mb-2 text-danger";
  }
});
async function searchReport() {
  const day = document.getElementById("report-date").value,
    q = document.getElementById("report-search").value,
    status = document.getElementById("report-status").value;
  const r = await apiFetch(
    `/api/report?date=${encodeURIComponent(day)}&q=${encodeURIComponent(q)}&status=${encodeURIComponent(status)}`,
  );
  const d = await r.json();
  const tbody = document.querySelector("#report-table tbody");
  tbody.innerHTML =
    d.rows
      .map(
        (x) =>
          `<tr><td>${escapeHtml(x.full_name)}</td><td>${escapeHtml(x.student_id)}</td><td>${escapeHtml(x.class_name)}</td><td>${escapeHtml(x.attendance_date)}</td><td>${escapeHtml(new Date(x.check_in_time).toLocaleTimeString("id-ID"))}</td><td>${escapeHtml(x.status)}</td></tr>`,
      )
      .join("") ||
    '<tr><td colspan="6" class="text-center text-secondary">Data tidak ditemukan.</td></tr>';
  document.getElementById("export-link").href =
    "/api/export.csv?date=" +
    encodeURIComponent(day) +
    "&status=" +
    encodeURIComponent(status) +
    "&q=" +
    encodeURIComponent(q);
}
document
  .getElementById("search-report")
  .addEventListener("click", searchReport);
