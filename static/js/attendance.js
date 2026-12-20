const video = document.getElementById("camera"),
  startButton = document.getElementById("start-camera");
const statusEl = document.getElementById("camera-status"),
  overlay = document.getElementById("camera-overlay"),
  message = document.getElementById("scan-message");
let stream = null,
  scanTimer = null,
  busy = false,
  lastKnown = "",
  cooldownUntil = 0;
function updateClock() {
  const d = new Date();
  document.getElementById("digital-clock").textContent = d.toLocaleTimeString(
    "id-ID",
    { hour12: false },
  );
  document.getElementById("digital-date").textContent = d.toLocaleDateString(
    "id-ID",
    { weekday: "long", day: "numeric", month: "long", year: "numeric" },
  );
}
setInterval(updateClock, 1000);
updateClock();
startButton.addEventListener("click", async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: "user",
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
      audio: false,
    });
    video.srcObject = stream;
    const updateWrapRatio = () => {
      if (video.videoWidth && video.videoHeight) {
        const wrap = video.closest(".video-wrap");
        if (wrap) {
          wrap.style.aspectRatio = `${video.videoWidth} / ${video.videoHeight}`;
        }
      }
    };
    video.addEventListener("loadedmetadata", updateWrapRatio);
    video.addEventListener("canplay", updateWrapRatio);
    updateWrapRatio();
    overlay.classList.add("d-none");
    statusEl.innerHTML =
      '<i class="bi bi-camera-video-fill me-1"></i>Kamera aktif';
    statusEl.classList.add("active");
    message.textContent = "Mendeteksi wajah…";
    scanTimer = setInterval(scanFrame, 1250);
  } catch (e) {
    statusEl.innerHTML =
      '<i class="bi bi-exclamation-triangle me-1"></i>Kamera gagal';
    message.textContent =
      e.name === "NotAllowedError"
        ? "Izin kamera ditolak. Izinkan kamera pada browser lalu muat ulang."
        : "Kamera tidak dapat dibuka. Pastikan tidak sedang dipakai aplikasi lain.";
  }
});
async function scanFrame() {
  if (
    busy ||
    Date.now() < cooldownUntil ||
    video.readyState < 2 ||
    video.videoWidth === 0
  )
    return;
  busy = true;
  try {
    const c = document.createElement("canvas");
    c.width = video.videoWidth;
    c.height = video.videoHeight;
    c.getContext("2d").drawImage(video, 0, 0);
    const res = await apiFetch("/api/recognize", {
      method: "POST",
      body: JSON.stringify({ image: c.toDataURL("image/jpeg", 0.78) }),
    });
    const data = await res.json();
    if (data.state === "no_face") {
      lastKnown = "";
      const detail = data.message || "Wajah belum terlihat.";
      message.textContent = detail;
      showResult("Atur posisi wajah", detail, "idle");
      return;
    }
    if (data.state === "unknown") {
      message.textContent = data.message;
      showResult("Wajah belum terdaftar", data.message, "unknown");
      return;
    }
    if (data.state === "liveness") {
      message.textContent = data.message;
      showResult("Verifikasi gerakan", data.message, "liveness", data);
      return;
    }
    if (data.state === "recognized") {
      message.textContent = data.message;
      showResult(
        data.already_checked_in ? "Sudah absen" : "Absensi berhasil",
        data.message,
        "recognized",
        data,
      );
      const identity = data.student_id;
      lastKnown = identity;
      cooldownUntil = Date.now() + 10000;
      setTimeout(() => {
        document.getElementById("result-title").textContent = "Siap mendeteksi";
        document.getElementById("result-copy").textContent =
          "Sistem siap untuk pengguna berikutnya.";
        document.getElementById("result-panel").className =
          "result-panel result-idle";
        document.getElementById("person-info").classList.add("d-none");
      }, 8000);
      return;
    }
    if (data.error) message.textContent = data.error;
  } catch (e) {
    message.textContent = "Koneksi terganggu. Sistem akan mencoba lagi.";
  } finally {
    busy = false;
  }
}
function showResult(title, copy, state, data = {}) {
  document.getElementById("result-title").textContent = title;
  document.getElementById("result-copy").textContent = copy;
  document.getElementById("result-panel").className =
    "result-panel result-" + state;
  const p = document.getElementById("person-info");
  if (data.name) {
    p.classList.remove("d-none");
    document.getElementById("person-name").textContent = data.name;
    document.getElementById("person-id").textContent =
      "NIM / ID " + data.student_id;
    if (data.status) {
      document.getElementById("person-status").textContent = data.status;
      document.getElementById("person-time").textContent = data.time;
    }
  }
}
window.addEventListener("pagehide", () => {
  clearInterval(scanTimer);
  stream?.getTracks().forEach((t) => t.stop());
});
