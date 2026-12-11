const $ = (id) => document.getElementById(id);
let es = null;
let terminal = false;

// ---- tema (dark default, pilihan disimpan di localStorage) ----
const savedTheme = localStorage.getItem("theme");
if (savedTheme) document.documentElement.dataset.theme = savedTheme;
$("theme").textContent = document.documentElement.dataset.theme === "light" ? "🌙" : "☀️";
$("theme").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("theme", next);
  $("theme").textContent = next === "light" ? "🌙" : "☀️";
});

// ---- state UI ----
function showError(msg) {
  const el = $("error");
  el.textContent = msg || "";
  el.hidden = !msg;
}

function setLoading(on) {
  $("btn").disabled = on;
  $("btn").querySelector(".spinner").hidden = !on;
  $("btn-label").textContent = on ? "Memproses…" : "Download";
}

function resetUI() {
  showError("");
  terminal = false;
  $("status").hidden = false;
  $("state").textContent = "Mengantre…";
  $("pct").textContent = "0%";
  $("fill").style.width = "0%";
  $("speed").textContent = "";
  $("eta").textContent = "";
  $("images").hidden = true;
  $("info").hidden = true;
  $("save").hidden = true;
}

function fmtDuration(seconds) {
  if (seconds == null || seconds === "") return "";
  const s = Math.round(Number(seconds));
  if (!Number.isFinite(s)) return "";
  const p = (n) => String(n).padStart(2, "0");
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return h ? `${h}:${p(m)}:${p(sec)}` : `${m}:${p(sec)}`;
}

// ---- riwayat unduhan (diambil 1x saat muat, di-refresh setelah job selesai) ----
async function loadHistory() {
  const ul = $("history-list");
  const put = (text, cls) => {
    ul.textContent = "";
    const li = document.createElement("li");
    li.className = cls;
    li.textContent = text;
    ul.appendChild(li);
  };
  try {
    const res = await fetch("/api/history");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const rows = await res.json();
    if (!rows.length) return put("Belum ada unduhan.", "empty");
    ul.textContent = "";
    for (const r of rows) {
      const li = document.createElement("li");
      const title = document.createElement("span");
      title.className = "h-title";
      title.textContent = r.title;
      const badge = document.createElement("span");
      badge.className = `badge ${r.type}`;
      badge.textContent = r.type === "gallery" ? "galeri" : "video";
      const date = document.createElement("span");
      date.className = "h-date";
      date.textContent = new Date(r.created_at).toLocaleString();
      const link = document.createElement("a");
      link.className = "h-url";
      link.href = r.url;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = r.url;
      li.append(title, badge, date, link);
      ul.appendChild(li);
    }
  } catch {
    put("Riwayat tidak tersedia.", "empty");
  }
}
loadHistory();

$("dl-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  setLoading(true);
  resetUI();
  try {
    const res = await fetch("/api/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: $("url").value.trim(), format: $("format").value }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : `Permintaan gagal (HTTP ${res.status})`);
    }
    watch(data.job_id);
  } catch (err) {
    showError(err.message);
  } finally {
    setLoading(false);
  }
});

function watch(jobId) {
  if (es) es.close();
  es = new EventSource(`/api/progress/${jobId}`);

  es.addEventListener("progress", (e) => {
    const d = JSON.parse(e.data);
    $("state").textContent = d.status === "running" ? "Mengunduh…" : "Menunggu…";
    const pct = d.percent ?? 0;
    $("pct").textContent = `${pct}%`;
    $("fill").style.width = `${pct}%`;
    $("speed").textContent = d.speed || "";
    $("eta").textContent = d.eta ? `ETA ${d.eta}` : "";
    if (d.images != null) {
      $("images").hidden = false;
      $("images").textContent = `${d.images} gambar`;
    }
  });

  es.addEventListener("done", (e) => {
    const d = JSON.parse(e.data);
    terminal = true;
    $("state").textContent = "Selesai ✓";
    $("pct").textContent = "100%";
    $("fill").style.width = "100%";
    $("speed").textContent = "";
    $("eta").textContent = "";
    if (d.images != null) $("images").textContent = `${d.images} gambar`;

    const meta = d.meta || {};
    if (meta.title || meta.thumbnail) {
      $("info").hidden = false;
      $("title").textContent = meta.title || "";
      const dur = fmtDuration(meta.duration);
      $("duration").textContent = dur ? `Durasi ${dur}` : "";
      if (meta.thumbnail) {
        $("thumb").hidden = false;
        $("thumb").src = meta.thumbnail;
      }
    }

    const save = $("save");
    save.href = d.file_url || `/api/file/${jobId}`;
    save.hidden = false;
    loadHistory(); // job baru saja selesai → riwayat ikut diperbarui
    es.close();
  });

  es.addEventListener("error", (e) => {
    // "error" dari server membawa data; error koneksi asli tidak punya data
    if (e.data) {
      const d = JSON.parse(e.data);
      terminal = true;
      $("state").textContent = "Gagal";
      showError(d.message || "Terjadi kesalahan");
      es.close();
    }
  });

  es.onerror = () => {
    // EventSource otomatis reconnect; hentikan agar tidak loop tanpa henti
    if (terminal) return;
    $("state").textContent = "Koneksi terputus";
    showError("Koneksi progres terputus. Muat ulang halaman dan coba lagi.");
    es.close();
  };
}
