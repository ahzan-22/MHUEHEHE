const $ = (id) => document.getElementById(id);
let es = null;
let terminal = false;
let selectedFormat = "mp4";
let pendingFiles = []; // hasil job terakhir: [url] video tunggal / banyak url gambar galeri

// state detail info URL — dideklarasikan paling atas karena dipakai scheduleInfo() saat load
// (let di bawah titik pemakaian = ReferenceError "before initialization" → script mati)
let infoTimer = null;
let infoUrl = ""; // URL yang sedang dirender
let infoData = null; // hasil terakhir, dirender ulang saat ganti format
const infoCache = new Map(); // URL → hasil, hindari request ulang

// ---- tema gelap/terang (Tailwind darkMode: 'class' → class `dark` di body) ----
const savedTheme = localStorage.getItem("theme");
if (savedTheme === "dark") document.body.classList.add("dark");
function syncThemeBtn() {
  const dark = document.body.classList.contains("dark");
  $("theme-toggle").querySelector(".material-symbols-outlined").textContent = dark ? "light_mode" : "dark_mode";
  $("theme-toggle").querySelector("span:last-child").textContent = dark ? "Terang" : "Gelap";
}
syncThemeBtn();
$("theme-toggle").addEventListener("click", () => {
  document.body.classList.toggle("dark");
  localStorage.setItem("theme", document.body.classList.contains("dark") ? "dark" : "light");
  syncThemeBtn();
});

// ---- pemilihan format (mp4 | mp3 | gallery) ----
function selectFormat(el) {
  selectedFormat = el.dataset.format || "mp4";
  document.querySelectorAll(".format-btn").forEach((btn) => {
    const active = btn === el;
    btn.classList.toggle("bg-ink", active);
    btn.classList.toggle("text-white", active);
    btn.classList.toggle("bg-card", !active);
    btn.classList.toggle("border", !active);
    btn.classList.toggle("border-border-line", !active);
    btn.classList.toggle("text-ink-muted", !active);
  });
  if (infoData) renderDetail(); // ukuran & chip tipe ikut format terbaru
}

// ---- deteksi platform dari URL (paste/typing → badge di input) ----
const PLATFORMS = [
  ["youtube.com", "YouTube"], ["youtu.be", "YouTube"],
  ["tiktok.com", "TikTok"],
  ["instagram.com", "Instagram"], ["instagr.am", "Instagram"],
  ["x.com", "X"], ["twitter.com", "X"],
  ["reddit.com", "Reddit"], ["redd.it", "Reddit"],
  ["pixiv.net", "Pixiv"],
  ["imgur.com", "Imgur"],
  ["flickr.com", "Flickr"],
  ["pinterest.com", "Pinterest"], ["pin.it", "Pinterest"],
  ["tumblr.com", "Tumblr"],
  ["deviantart.com", "DeviantArt"],
  ["artstation.com", "ArtStation"],
];

function detectPlatform(url) {
  try {
    const host = new URL(url.trim()).hostname.replace(/^www\./, "");
    for (const [domain, name] of PLATFORMS) {
      if (host === domain || host.endsWith("." + domain)) return name;
    }
  } catch {
    return ""; // URL belum lengkap / belum valid
  }
  return "";
}

function updatePlatformBadge() {
  const badge = $("platform-badge");
  const name = detectPlatform($("url-input").value);
  if (!name) {
    badge.style.display = "none"; // inline style mengalahkan class md:inline-flex
    return;
  }
  badge.querySelector("span:last-child").textContent = `${name} terdeteksi`;
  badge.style.display = "inline-flex";
  badge.classList.add("scale-105");
  setTimeout(() => badge.classList.remove("scale-105"), 200);
}

// ---- contoh URL dari pill platform ----
function fillSample(url) {
  $("url-input").value = url;
  updatePlatformBadge();
  scheduleInfo();
}
$("url-input").addEventListener("input", () => {
  updatePlatformBadge();
  scheduleInfo();
});
updatePlatformBadge(); // state awal (input kosong → badge tersembunyi)
scheduleInfo();

// ---- detail info URL (POST /api/info → preview sebelum unduh) ----
// (state infoTimer/infoUrl/infoData/infoCache dideklarasikan di paling atas file)

function fmtSize(bytes) {
  if (!bytes) return "";
  const units = ["B", "KB", "MB", "GB"];
  let v = bytes;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(i === 0 || v >= 100 ? 0 : 1)} ${units[i]}`;
}

function fmtDur(sec) {
  sec = Math.round(sec);
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  const mm = h ? String(m).padStart(2, "0") : String(m);
  return `${h ? h + ":" : ""}${mm}:${String(s).padStart(2, "0")}`;
}

function fmtDate(ymd) {
  ymd = String(ymd || "");
  if (ymd.length !== 8) return "";
  const d = new Date(+ymd.slice(0, 4), +ymd.slice(4, 6) - 1, +ymd.slice(6, 8));
  return d.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
}

function scheduleInfo() {
  clearTimeout(infoTimer);
  const url = $("url-input").value.trim();
  if (!url) {
    infoUrl = "";
    infoData = null;
    $("url-detail").hidden = true;
    return;
  }
  if (url === infoUrl && infoData) return;
  infoTimer = setTimeout(() => fetchDetail(url), 700); // debounce: tunggu pengguna selesai nempel/ketik
}

async function fetchDetail(url) {
  if (infoCache.has(url)) {
    infoUrl = url;
    infoData = infoCache.get(url);
    renderDetail();
    return;
  }
  infoUrl = url;
  infoData = null;
  const card = $("url-detail");
  card.hidden = false;
  $("detail-head").hidden = true;
  $("detail-thumb").hidden = true;
  $("detail-title").textContent = "Mengambil info…";
  $("detail-uploader").textContent = "";
  $("detail-stats").textContent = "";
  try {
    const res = await fetch("/api/info", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if ($("url-input").value.trim() !== url) return; // URL sudah berubah → buang hasil basi
    infoCache.set(url, data);
    infoData = data;
    renderDetail();
  } catch {
    // info gagal/bukan penghalang unduh → kartu disembunyikan diam-diam
    if ($("url-input").value.trim() === url) card.hidden = true;
  }
}

function renderDetail() {
  const d = infoData;
  if (!d) return;
  const isGallery = d.type === "gallery";
  $("url-detail").hidden = false;
  $("detail-head").hidden = false;
  $("detail-type").textContent = isGallery ? "GALERI" : selectedFormat === "mp3" ? "MP3" : "MP4";
  let host = "";
  try { host = new URL(infoUrl).hostname.replace(/^www\./, ""); } catch { /* URL tak valid */ }
  $("detail-platform").textContent = detectPlatform(infoUrl) || host || "—";
  const quality = isGallery ? `${d.count || 0} gambar` : d.quality || "";
  $("detail-quality").textContent = quality;
  $("detail-quality").hidden = !quality;
  const size = isGallery ? d.images_size : selectedFormat === "mp3" ? d.audio_size : d.video_size;
  $("detail-size").textContent = size ? `Estimasi ${fmtSize(size)}` : "Ukuran —";
  $("detail-title").textContent = d.title || "(tanpa judul)";
  $("detail-uploader").textContent = d.uploader ? `Akun: ${d.uploader}` : "";
  const thumb = $("detail-thumb");
  if (d.thumbnail) {
    thumb.src = d.thumbnail;
    thumb.hidden = false;
  } else {
    thumb.hidden = true;
    thumb.removeAttribute("src");
  }
  const bits = [];
  if (d.duration) bits.push(`Durasi ${fmtDur(d.duration)}`);
  if (d.views) bits.push(`${Number(d.views).toLocaleString("id-ID")} tayangan`);
  if (d.upload_date) bits.push(`Diunggah ${fmtDate(d.upload_date)}`);
  $("detail-stats").textContent = bits.join(" · ");
}

// thumbnail gagal dimuat (hotlink protection) → sembunyikan saja
$("detail-thumb").addEventListener("error", () => { $("detail-thumb").hidden = true; });

// ---- pesan error di bawah input ----
function showError(msg) {
  const el = $("error");
  el.textContent = msg || "";
  el.hidden = !msg;
}

// ---- mulai unduh ----
async function startDownload() {
  const url = $("url-input").value.trim();
  showError("");
  if (!url) return showError("Tempel URL dulu sebelum mengunduh.");
  const btn = $("download-btn");
  btn.disabled = true;
  try {
    const res = await fetch("/api/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      // shortcut: backend hanya menerima mp4|mp3; tipe gallery dideteksi dari URL,
      // jadi tombol "Galeri" ikut mengirim mp4 (diabaikan runner gallery-dl)
      body: JSON.stringify({ url, format: selectedFormat === "gallery" ? "mp4" : selectedFormat }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Permintaan gagal (HTTP ${res.status})`);
    watch(data.job_id);
  } catch (err) {
    showError(err.message);
    btn.disabled = false;
  }
}
$("download-btn").addEventListener("click", startDownload);
$("url-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") startDownload();
});

// ---- pantau progres via SSE ----
function resetProgressCard() {
  const card = $("active-download-card");
  card.classList.remove("hidden");
  $("progress-percent").textContent = "0%";
  $("progress-bar").style.width = "0%";
  $("progress-title").textContent = "Mengantre…";
  $("progress-stats").textContent = "";
  $("progress-thumb").hidden = true;
  $("save-btn").hidden = true;
}

function watch(jobId) {
  if (es) es.close();
  terminal = false;
  resetProgressCard();
  es = new EventSource(`/api/progress/${jobId}`);

  es.addEventListener("progress", (e) => {
    const d = JSON.parse(e.data);
    const pct = d.percent ?? 0;
    $("progress-percent").textContent = `${pct}%`;
    $("progress-bar").style.width = `${pct}%`;
    $("progress-title").textContent = d.status === "running" ? "Mengunduh…" : "Menunggu…";
    const bits = [];
    if (d.speed) bits.push(d.speed);
    if (d.eta) bits.push(`ETA ${d.eta}`);
    if (d.images != null) bits.push(`${d.images} gambar`);
    $("progress-stats").textContent = bits.join(" · ");
  });

  es.addEventListener("done", (e) => {
    const d = JSON.parse(e.data);
    terminal = true;
    const meta = d.meta || {};
    $("progress-percent").textContent = "100%";
    $("progress-bar").style.width = "100%";
    $("progress-title").textContent = meta.title || d.filename || "Selesai ✓";
    const bits = [];
    if (d.filename) bits.push(d.filename);
    if (meta.images != null) bits.push(`${meta.images} gambar`);
    $("progress-stats").textContent = bits.join(" · ");
    if (meta.thumbnail) {
      $("progress-thumb").src = meta.thumbnail;
      $("progress-thumb").hidden = false;
    }
    // galeri = banyak file (tanpa zip) → tombol simpan mengunduh tiap gambar
    pendingFiles = d.files && d.files.length ? d.files : [d.file_url || `/api/file/${jobId}`];
    const save = $("save-btn");
    save.href = pendingFiles[0];
    save.querySelector("#save-label").textContent =
      pendingFiles.length > 1 ? `Simpan ${pendingFiles.length} gambar` : "Simpan ke perangkat";
    save.hidden = false;
    es.close();
    $("download-btn").disabled = false;
    loadHistory(); // job selesai → record sudah masuk SQLite, segarkan daftar
  });

  es.addEventListener("error", (e) => {
    // "error" dari server membawa data; error koneksi asli tidak punya data
    if (e.data) {
      terminal = true;
      const d = JSON.parse(e.data);
      $("progress-title").textContent = "Gagal";
      showError(d.message || "Terjadi kesalahan");
      es.close();
      $("download-btn").disabled = false;
    }
  });

  es.onerror = () => {
    // EventSource otomatis reconnect; hentikan agar tidak loop tanpa henti
    if (terminal) return;
    $("progress-title").textContent = "Koneksi terputus";
    showError("Koneksi progres terputus. Muat ulang halaman dan coba lagi.");
    es.close();
    $("download-btn").disabled = false;
  };
}

// ---- tombol simpan ----
// Video (1 file): perilaku anchor biasa. Galeri (banyak file): unduh tiap gambar
// berurutan — browser akan meminta izin "allow multiple downloads" sekali.
$("save-btn").addEventListener("click", (e) => {
  if (pendingFiles.length > 1) {
    e.preventDefault();
    pendingFiles.forEach((url, idx) => {
      setTimeout(() => {
        const a = document.createElement("a");
        a.href = url;
        a.download = "";
        document.body.appendChild(a);
        a.click();
        a.remove();
      }, idx * 500);
    });
  }
  setTimeout(() => {
    $("active-download-card").classList.add("hidden");
    loadHistory();
  }, 300);
});

// ---- riwayat unduhan (10 terakhir dari GET /api/history) ----
async function loadHistory() {
  const box = $("history-list");
  const put = (text) => {
    box.textContent = "";
    const p = document.createElement("p");
    p.className = "py-3 text-xs text-ink-muted italic";
    p.textContent = text;
    box.appendChild(p);
  };
  try {
    const res = await fetch("/api/history");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const rows = await res.json();
    if (!rows.length) return put("Belum ada unduhan.");
    box.textContent = "";
    for (const r of rows) box.appendChild(historyRow(r));
  } catch {
    put("Riwayat tidak tersedia.");
  }
}

// ---- hapus seluruh riwayat ----
$("history-clear").addEventListener("click", async () => {
  if (!confirm("Hapus seluruh riwayat unduhan? Tindakan ini tidak bisa dibatalkan.")) return;
  const btn = $("history-clear");
  btn.disabled = true;
  try {
    const res = await fetch("/api/history", { method: "DELETE" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    await loadHistory();
  } catch {
    showError("Gagal menghapus riwayat. Coba lagi.");
  } finally {
    btn.disabled = false;
  }
});

function historyRow(r) {
  const isGallery = r.type === "gallery";
  const row = document.createElement("div");
  row.className = "group py-3 first:pt-0 flex items-center justify-between gap-3";

  const left = document.createElement("div");
  left.className = "flex items-center gap-3 min-w-0";

  const iconBox = document.createElement("div");
  iconBox.className = "w-14 h-10 rounded-lg bg-subtle flex items-center justify-center shrink-0";
  const icon = document.createElement("span");
  icon.className = "material-symbols-outlined text-ink-muted";
  icon.textContent = isGallery ? "collections" : "movie";
  iconBox.appendChild(icon);

  const text = document.createElement("div");
  text.className = "min-w-0";
  const title = document.createElement("p");
  title.className = "text-sm font-medium text-ink truncate";
  title.textContent = r.title;
  const sub = document.createElement("p");
  sub.className = "text-xs text-ink-muted font-mono truncate";

  const badge = document.createElement("span");
  badge.className = `mr-1.5 inline-block px-1.5 py-0.5 rounded-full text-[10px] font-semibold ${
    isGallery ? "bg-teal-badge/10 text-teal-badge" : "bg-accent/10 text-accent"
  }`;
  badge.textContent = isGallery ? "GALERI" : "MP4";
  sub.appendChild(badge);
  sub.appendChild(document.createTextNode(
    `${new Date(r.created_at).toLocaleString()} · ${r.url}`
  ));
  text.append(title, sub);
  left.append(iconBox, text);

  const open = document.createElement("a");
  open.href = r.url;
  open.target = "_blank";
  open.rel = "noopener";
  open.className = "px-3 py-1.5 rounded-lg bg-subtle hover:bg-ink hover:text-white text-xs font-medium text-ink shrink-0 transition-all no-underline";
  open.textContent = "Buka";

  row.append(left, open);
  return row;
}

loadHistory();
