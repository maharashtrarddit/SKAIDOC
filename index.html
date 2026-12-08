<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SKAIDOC – AI PDF to Word Converter</title>
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;700;800&family=Noto+Sans+Devanagari:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{
  --sky:#2aa7e8; --sky-dark:#1583c2; --sky-soft:#dff2fd; --bg:#f1f8fd;
  --ink:#16283a; --muted:#587086; --line:#d3e6f3; --error:#c0392b;
}
*{box-sizing:border-box}
html,body{margin:0}
body{font-family:"Plus Jakarta Sans","Noto Sans Devanagari",system-ui,sans-serif;background:var(--bg);color:var(--ink);min-height:100vh;display:flex;flex-direction:column}
header{background:#fff;border-bottom:1px solid var(--line);padding:0 28px;height:64px;display:flex;align-items:center;gap:36px}
.logo{font-weight:800;font-size:26px;letter-spacing:-.5px;color:var(--ink);text-decoration:none}
.logo{display:flex;align-items:center}
.logo img{display:block;height:40px;width:auto;max-width:100%}
nav{display:flex;gap:28px;font-weight:700;font-size:14px}
nav a{color:var(--ink);text-decoration:none}
nav a:hover,nav a[aria-current]{color:var(--sky-dark)}
main{flex:1;text-align:center;padding:56px 20px 40px}
h1{font-size:clamp(30px,5vw,44px);font-weight:800;margin:0 0 14px;letter-spacing:-.8px}
.sub{font-size:19px;color:var(--muted);margin:0 0 4px}
.sub small{display:block;font-size:14px}
.sub small b{color:var(--sky-dark)}
.stage{max-width:640px;margin:40px auto 0}
.drop{border:2px dashed #9fd3f2;border-radius:16px;background:#fff;padding:44px 20px 34px;transition:.15s}
.drop.over{background:var(--sky-soft);border-color:var(--sky)}
.btn{display:inline-block;border:0;cursor:pointer;font:inherit;font-weight:800;color:#fff;background:var(--sky);border-radius:10px;padding:22px 52px;font-size:22px;box-shadow:0 4px 0 var(--sky-dark)}
.btn:hover{background:#1c9bdd}
.btn:active{transform:translateY(2px);box-shadow:0 2px 0 var(--sky-dark)}
.btn:focus-visible,.link:focus-visible{outline:3px solid #0b5f8f;outline-offset:3px}
.btn[disabled]{background:#9bc9e4;box-shadow:none;cursor:wait}
.hint{margin:16px 0 0;color:var(--muted);font-size:14px}
.file{display:none;margin:0 auto;align-items:center;gap:14px;text-align:left;max-width:460px}
.file.show{display:flex}
.badge{flex:none;width:48px;height:58px;border-radius:6px;background:var(--sky);color:#fff;font-weight:800;font-size:13px;display:grid;place-items:center}
.fname{font-weight:700;word-break:break-all}
.fsize{color:var(--muted);font-size:13px}
.link{margin-left:auto;background:none;border:0;color:var(--sky-dark);font:inherit;font-weight:700;cursor:pointer;text-decoration:underline}
.actions{margin-top:26px;display:none}
.actions.show{display:block}
.status{margin-top:22px;min-height:24px;font-weight:500}
.status.err{color:var(--error);background:#fdeceb;border-radius:10px;padding:12px 16px;text-align:left;word-break:break-word}
.bar{height:6px;border-radius:3px;background:var(--sky-soft);overflow:hidden;margin:18px auto 0;max-width:320px;display:none}
.bar i{display:block;height:100%;width:40%;background:var(--sky);border-radius:3px;animation:slide 1.1s ease-in-out infinite}
.bar.on{display:block}
@keyframes slide{0%{margin-left:-40%}100%{margin-left:100%}}
.done a.btn{text-decoration:none}
.points{display:flex;gap:14px;flex-wrap:wrap;justify-content:center;margin:34px auto 0;max-width:640px;font-size:14px;color:var(--muted)}
.points span{background:#fff;border:1px solid var(--line);border-radius:999px;padding:8px 16px}
footer{padding:22px;text-align:center;color:var(--muted);font-size:13px;border-top:1px solid var(--line);background:#fff}

nav a{padding:22px 0;border-bottom:3px solid transparent}
nav a[aria-current]{border-bottom-color:var(--sky)}
.dd{position:relative}
.ddbtn{font:inherit;font-weight:700;font-size:14px;color:var(--ink);background:none;border:0;border-bottom:3px solid transparent;padding:22px 0;cursor:pointer}
.ddbtn:hover,.ddbtn.cur{color:var(--sky-dark)}
.ddbtn.cur{border-bottom-color:var(--sky)}
.ddbtn:focus-visible,nav a:focus-visible{outline:3px solid #0b5f8f;outline-offset:2px}
.menu{display:none;position:absolute;top:100%;left:-12px;min-width:230px;background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 10px 28px rgba(22,40,58,.14);padding:6px;z-index:30}
.dd.open .menu{display:block}
.ico{width:28px;height:28px;margin-right:12px;flex:none;filter:drop-shadow(0 1px 1.5px rgba(22,40,58,.25))}
.menu{min-width:280px}.mh{font-size:12px;font-weight:800;letter-spacing:.06em;color:var(--muted);padding:10px 14px 4px;text-transform:uppercase}.mh:not(:first-child){margin-top:6px;border-top:1px solid var(--line);padding-top:14px}
@media (hover:hover){.dd:hover .menu{display:block}}
nav .menu a{display:flex;align-items:center;padding:7px 14px;border-radius:8px;border-bottom:0;white-space:nowrap}
nav .menu a:hover{background:var(--sky-soft)}
nav .menu a[aria-current]{background:var(--sky-soft);border-bottom:0}
.panel[hidden]{display:none}
.list{list-style:none;margin:0 auto;padding:0;max-width:520px;text-align:left;display:none}
.list.show{display:block}
.list li{display:flex;align-items:center;gap:12px;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:8px}
.list .badge{width:34px;height:42px;font-size:11px}
.list .fname{flex:1;font-size:14px}
.ic{flex:none;width:34px;height:34px;border-radius:8px;border:1px solid var(--line);background:#fff;color:var(--sky-dark);font-size:16px;font-weight:700;cursor:pointer}
.ic:hover:not([disabled]){background:var(--sky-soft)}
.ic[disabled]{opacity:.35;cursor:default}
.ic:focus-visible{outline:3px solid #0b5f8f;outline-offset:2px}
.addmore{margin:6px 0 0;display:none}
.addmore.show{display:block}
.opts{display:none;max-width:460px;margin:22px auto 0;text-align:left}
.opts.show{display:block}
.opts label{display:block;font-weight:700;font-size:14px;margin-bottom:14px}
.opts [hidden]{display:none}
.opts select,.opts input{display:block;width:100%;margin-top:6px;font:inherit;font-weight:500;padding:11px 12px;border:1px solid var(--line);border-radius:10px;background:#fff;color:var(--ink)}
.opts select:focus-visible,.opts input:focus-visible{outline:3px solid #0b5f8f;outline-offset:2px}
.opts small{display:block;font-weight:400;color:var(--muted);margin-top:4px}
@media (prefers-reduced-motion:reduce){.bar i{animation:none;width:100%}}
@media (max-width:640px){header{height:auto;flex-wrap:wrap;padding:10px 16px;gap:6px 16px}nav{width:100%;flex-wrap:wrap;gap:0 18px}nav>a,.ddbtn{padding:10px 0}.menu{position:static;box-shadow:none;border:0;padding:0 0 6px 6px;min-width:0}.dd:hover .menu{display:none}.dd.open .menu{display:block}.btn{padding:18px 34px;font-size:19px}}
.sgbar{display:flex;justify-content:center;align-items:center;gap:18px;margin-bottom:10px}.sgbar .link{margin-left:0}.sgbar .link:disabled{opacity:.4;cursor:default;text-decoration:none}
.sgwrap{position:relative;display:inline-block;max-width:100%;border:1px solid var(--line);box-shadow:0 6px 20px rgba(22,40,58,.12);background:#fff;line-height:0;touch-action:none}
.sgwrap canvas{max-width:100%}
.sgbox{position:absolute;border:2px dashed var(--sky-dark);background:rgba(42,167,232,.16);cursor:move;display:flex;align-items:center;justify-content:center;color:var(--sky-dark);font-weight:700;font-size:13px;line-height:1;touch-action:none;user-select:none}
.sgbox i{position:absolute;right:-7px;bottom:-7px;width:14px;height:14px;background:var(--sky-dark);border:2px solid #fff;border-radius:50%;cursor:nwse-resize}
#sgwork[hidden]{display:none}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
<defs>
  <linearGradient id="gw" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4a8af0"/><stop offset="1" stop-color="#1c4fb0"/></linearGradient>
  <linearGradient id="gp" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff9a73"/><stop offset="1" stop-color="#e0502f"/></linearGradient>
  <linearGradient id="gx" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3ccb82"/><stop offset="1" stop-color="#157a48"/></linearGradient>
  <linearGradient id="gi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffc85a"/><stop offset="1" stop-color="#f08418"/></linearGradient>
  <linearGradient id="gb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd23f"/><stop offset="1" stop-color="#ffab00"/></linearGradient>
  <path id="pg" d="M7.5 1.5h9.8l6.2 6.2v17.3a2 2 0 0 1-2 2h-14a2 2 0 0 1-2-2v-21.5a2 2 0 0 1 2-2z"/>
  <path id="fold" d="M17.3 1.5v4.2a2 2 0 0 0 2 2h4.2z" fill="#fff" fill-opacity=".45"/>
  <g id="d-word"><use href="#pg" fill="url(#gw)"/><use href="#fold"/><text x="12.5" y="16.5" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="11" fill="#fff">W</text></g>
  <g id="d-ppt"><use href="#pg" fill="url(#gp)"/><use href="#fold"/><text x="12.5" y="16.5" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="11" fill="#fff">P</text></g>
  <g id="d-xls"><use href="#pg" fill="url(#gx)"/><use href="#fold"/><text x="12.5" y="16.5" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="11" fill="#fff">X</text></g>
  <g id="d-img"><use href="#pg" fill="url(#gi)"/><use href="#fold"/><circle cx="10.5" cy="11" r="1.8" fill="#fff"/><path d="M5.5 20.5l4.8-6 3 3.5 2.2-2.6 4 5.1z" fill="#fff"/></g>
  <g id="badge"><rect x="15.5" y="16" width="11.5" height="11.5" rx="3.2" fill="url(#gb)" stroke="#fff" stroke-width="1.5"/><path d="M18.4 21.8h5.8M21.8 19.2l2.6 2.6-2.6 2.6" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></g>
</defs></svg>
<header>
  <a class="logo" href="/" aria-label="SKAIDOC home"><img src="/logo.jpg" alt="SKAIDOC" width="170" height="40"></a>
  <nav>
    <div class="dd" id="dd">
      <button class="ddbtn" id="ddbtn" type="button" aria-haspopup="true" aria-expanded="false" aria-controls="ddmenu">Convert PDF <span aria-hidden="true">&#9662;</span></button>
      <div class="menu" id="ddmenu">
        <div class="mh">Convert from PDF</div>
        <a href="#word" id="t-word"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-word"/></svg>PDF to Word</a>
        <a href="#ppt" id="t-ppt"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-ppt"/></svg>PDF to PowerPoint</a>
        <a href="#excel" id="t-excel"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-xls"/></svg>PDF to Excel</a>
        <a href="#image" id="t-image"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-img"/></svg>PDF to Image</a>
        <div class="mh">Convert to PDF</div>
        <a href="#jpgpdf" id="t-jpgpdf"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-img"/><use href="#badge"/></svg>JPG to PDF</a>
        <a href="#wordpdf" id="t-wordpdf"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-word"/><use href="#badge"/></svg>WORD to PDF</a>
        <a href="#pptpdf" id="t-pptpdf"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-ppt"/><use href="#badge"/></svg>POWERPOINT to PDF</a>
        <a href="#xlpdf" id="t-xlpdf"><svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><use href="#d-xls"/><use href="#badge"/></svg>EXCEL to PDF</a>
      </div>
    </div>
    <a href="#merge" id="t-merge">Merge PDF</a>
    <a href="#split" id="t-split">Split PDF</a>
    <a href="#compress" id="t-compress">Compress PDF</a>
    <a href="#sign" id="t-sign">Sign PDF</a>
    <a href="#audio" id="t-audio">Audio to Word</a>
  </nav>
</header>

<main>
  <h1 id="h1">PDF to WORD Converter</h1>
  <p class="sub"><span id="sub">Convert standard and scanned PDFs into editable Word documents using AI.</span>
    <small id="small">Works with <b>Marathi, Hindi and English</b>.</small></p>

  <div class="stage">
  <section class="panel" id="p-word">
    <div class="drop" id="drop">
      <div id="pick">
        <button class="btn" id="choose" type="button">Select PDF file</button>
        <p class="hint">or drop PDF here</p>
      </div>

      <div class="file" id="file">
        <div class="badge">PDF</div>
        <div>
          <div class="fname" id="fname"></div>
          <div class="fsize" id="fsize"></div>
        </div>
        <button class="link" id="remove" type="button">Remove</button>
      </div>

      <div class="actions" id="actions">
        <button class="btn" id="convert" type="button">Convert to WORD</button>
      </div>

      <div class="bar" id="bar" aria-hidden="true"><i></i></div>
      <div class="status" id="status" role="status" aria-live="polite"></div>
    </div>

    <div class="points">
      <span>Scanned PDFs supported</span>
      <span>Marathi and Hindi text kept as Unicode</span>
      <span>Tables become Word tables</span>
    </div>
  </section>

  <section class="panel" id="p-merge" hidden>
    <div class="drop" id="mdrop">
      <div id="mpick">
        <button class="btn" id="mchoose" type="button">Select PDF files</button>
        <p class="hint">or drop PDFs here. Select 2 or more files.</p>
      </div>
      <ul class="list" id="mlist"></ul>
      <p class="addmore" id="madd"><button class="link" id="maddbtn" type="button">Add more files</button></p>
      <div class="actions" id="mactions">
        <button class="btn" id="mmerge" type="button">Merge PDF</button>
      </div>
      <div class="bar" id="mbar" aria-hidden="true"><i></i></div>
      <div class="status" id="mstatus" role="status" aria-live="polite"></div>
    </div>
    <div class="points">
      <span>Merge in the order you choose</span>
      <span>Up to 20 files, 50 MB each</span>
      <span>Scanned PDFs keep their quality</span>
    </div>
  </section>
  <section class="panel" id="p-split" hidden>
    <div class="drop" id="sdrop">
      <div id="spick">
        <button class="btn" id="schoose" type="button">Select PDF file</button>
        <p class="hint">or drop PDF here</p>
      </div>
      <div class="file" id="sfile">
        <div class="badge">PDF</div>
        <div>
          <div class="fname" id="sfname"></div>
          <div class="fsize" id="sfsize"></div>
        </div>
        <button class="link" id="sremove" type="button">Remove</button>
      </div>
      <div class="opts" id="sopts">
        <label>Split mode
          <select id="smode">
            <option value="ranges">Custom ranges: each range as its own PDF</option>
            <option value="every">Every N pages</option>
            <option value="extract">Extract selected pages into one PDF</option>
          </select>
        </label>
        <label id="srange-wrap">Pages
          <input id="srange" type="text" placeholder="e.g. 1-3, 4-6, 9">
          <small>Use commas between ranges. "8-" means page 8 to the end.</small>
        </label>
        <label id="sn-wrap" hidden>Pages per file
          <input id="sn" type="number" min="1" value="1">
        </label>
      </div>
      <div class="actions" id="sactions">
        <button class="btn" id="ssplit" type="button">Split PDF</button>
      </div>
      <div class="bar" id="sbar" aria-hidden="true"><i></i></div>
      <div class="status" id="sstatus" role="status" aria-live="polite"></div>
    </div>
    <div class="points">
      <span>Split by range or every N pages</span>
      <span>Several files download as one ZIP</span>
      <span>Up to 50 MB</span>
    </div>
  </section>
  <section class="panel" id="p-compress" hidden>
    <div class="drop" id="cdrop">
      <div id="cpick">
        <button class="btn" id="cchoose" type="button">Select PDF file</button>
        <p class="hint">or drop PDF here</p>
      </div>
      <div class="file" id="cfile">
        <div class="badge">PDF</div>
        <div>
          <div class="fname" id="cfname"></div>
          <div class="fsize" id="cfsize"></div>
        </div>
        <button class="link" id="cremove" type="button">Remove</button>
      </div>
      <div class="opts" id="copts">
        <label>Compression level
          <select id="clevel">
            <option value="recommended" selected>Recommended: good quality, smaller size</option>
            <option value="extreme">Extreme: smallest size, lower image quality</option>
            <option value="low">Low: keeps full quality, saves less</option>
          </select>
        </label>
      </div>
      <div class="actions" id="cactions">
        <button class="btn" id="ccompress" type="button">Compress PDF</button>
      </div>
      <div class="bar" id="cbar" aria-hidden="true"><i></i></div>
      <div class="status" id="cstatus" role="status" aria-live="polite"></div>
    </div>
    <div class="points">
      <span>Shrinks scanned and image-heavy PDFs</span>
      <span>Text stays sharp and selectable</span>
      <span>Never returns a bigger file</span>
    </div>
  </section>
  </div>

  <input type="file" id="input" accept="application/pdf,.pdf" hidden>
  <input type="file" id="minput" accept="application/pdf,.pdf" multiple hidden>
  <input type="file" id="sinput" accept="application/pdf,.pdf" hidden>
  <input type="file" id="cinput" accept="application/pdf,.pdf" hidden>
</main>

<footer>© 2026 SKAIDOC • Files are automatically deleted after conversion</footer>

<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script>
// ---- Connect to your backend: change these two lines if your API differs ----
const API_URL = "/convert";   // your FastAPI upload endpoint
const FIELD   = "file";       // name of the upload field it expects
const MERGE_URL = "/merge";   // merge endpoint (merger.py)
const MERGE_FIELD = "files";  // must stay "files"
const COMPRESS_URL = "/compress"; // compress endpoint (compressor.py)
const SPLIT_URL = "/split";   // split endpoint (split.py)
// -----------------------------------------------------------------------------

const $ = id => document.getElementById(id);
const input = $("input"), drop = $("drop"), statusEl = $("status"), bar = $("bar");
let chosen = null;

const fmt = b => b > 1048576 ? (b/1048576).toFixed(1) + " MB" : Math.max(1, Math.round(b/1024)) + " KB";
const setStatus = (msg, err) => { statusEl.className = "status" + (err ? " err" : ""); statusEl.textContent = msg || ""; };

function setFile(f) {
  if (!f) return;
  if (f.type !== "application/pdf" && !/\.pdf$/i.test(f.name)) {
    setStatus("Please choose a PDF file.", true); return;
  }
  chosen = f;
  $("fname").textContent = f.name;
  $("fsize").textContent = fmt(f.size);
  $("pick").style.display = "none";
  $("file").classList.add("show");
  $("actions").classList.add("show");
  setStatus("");
}

function reset() {
  chosen = null; input.value = "";
  $("pick").style.display = "";
  $("file").classList.remove("show");
  $("actions").classList.remove("show");
  $("actions").classList.remove("done");
  $("convert").style.display = "";
  const old = document.getElementById("dl"); if (old) old.remove();
  setStatus("");
}

$("choose").onclick = () => input.click();
input.onchange = () => setFile(input.files[0]);
$("remove").onclick = reset;

["dragenter","dragover"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.add("over"); }));
["dragleave","drop"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", ev => setFile(ev.dataTransfer.files[0]));

$("convert").onclick = async () => {
  if (!chosen) return;
  const btn = $("convert");
  btn.disabled = true; btn.textContent = "Converting…";
  bar.classList.add("on");
  setStatus("Converting your PDF with AI. Large files can take a few minutes.");
  try {
    const fd = new FormData(); fd.append(FIELD, chosen);
    const res = await fetch(API_URL, { method: "POST", body: fd });
    if (!res.ok) {
      let msg = "Conversion failed.";
      try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
      catch (_) { msg = "Server error (" + res.status + ")."; }
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const name = chosen.name.replace(/\.pdf$/i, "") + ".docx";
    const a = document.createElement("a");
    a.id = "dl"; a.className = "btn"; a.href = url; a.download = name;
    a.textContent = "Download WORD";
    btn.style.display = "none";
    $("actions").appendChild(a);
    $("actions").classList.add("done");
    setStatus("Done. Your Word file is ready.");
    a.click();
  } catch (e) {
    setStatus("Error: " + e.message, true);
  } finally {
    btn.disabled = false; btn.textContent = "Convert to WORD";
    bar.classList.remove("on");
  }
};

// ---------------- Tool pages built from a small config ----------------
const TOOLS = [
  { key: "ppt", p: "pp", url: "/pdf-to-ppt", go: "Convert to POWERPOINT", busy: "Converting…", dl: "Download PowerPoint",
    text: ["PDF to POWERPOINT Converter", "Turn your PDF into PowerPoint slides.", "Pick Editable to change the text, or Image slides to keep the exact look."],
    opts: [{ name: "mode", label: "Slide type", choices: [["editable", "Editable: text and pictures you can change"], ["image", "Image slides: looks exactly like the PDF"]] }],
    points: ["Editable text boxes", "Scanned pages become pictures", "Marathi and Hindi supported"] },
  { key: "excel", p: "xl", url: "/pdf-to-excel", go: "Convert to EXCEL", busy: "Converting…", dl: "Download Excel", slow: true,
    text: ["PDF to EXCEL Converter", "Pull tables out of your PDF into an Excel workbook.", "Scanned PDFs and Marathi tables are read with AI."],
    opts: [{ name: "method", label: "Reading method", choices: [["auto", "Automatic: digital PDFs with tables (scans use AI)"], ["ai", "AI reading: scanned PDFs, photos, Marathi and Hindi"]] }],
    points: ["One sheet per table or page", "Numbers become real numbers", "Up to 40 pages with AI reading"] },
  { key: "image", p: "im", url: "/pdf-to-image", go: "Convert to IMAGE", busy: "Converting…", dl: "Download images",
    text: ["PDF to IMAGE Converter", "Save every page of your PDF as a picture.", "Several pages download together as one ZIP."],
    opts: [{ name: "fmt", label: "Image format", choices: [["jpg", "JPG: smaller files"], ["png", "PNG: sharper text"]] },
           { name: "dpi", label: "Quality", choices: [["150", "Standard (150 DPI)"], ["200", "High (200 DPI)"], ["100", "Low (100 DPI): smallest files"]] }],
    points: ["JPG or PNG", "Up to 200 pages", "ZIP for multi-page PDFs"] },
  { key: "jpgpdf", p: "j2", url: "/to-pdf", go: "Convert to PDF", busy: "Converting…", dl: "Download PDF",
    kind: "image", badge: "IMG", ext: ".pdf", accept: ".jpg,.jpeg,.png,.bmp,.gif,.tif,.tiff,.webp,image/*", exts: /\.(jpe?g|png|bmp|gif|tiff?|webp)$/i, bad: "Please choose an image file (JPG, PNG, etc.).",
    text: ["JPG to PDF Converter", "Turn your pictures into a PDF document.", "Also works with PNG, TIFF, GIF, BMP and WEBP."], opts: [],
    points: ["JPG, PNG, TIFF and more", "Transparent images get a white background", "Multi-page TIFF stays multi-page"] },
  { key: "wordpdf", p: "w2", url: "/to-pdf", go: "Convert to PDF", busy: "Converting…", dl: "Download PDF",
    kind: "Word", badge: "DOC", ext: ".pdf", accept: ".doc,.docx,.odt,.rtf", exts: /\.(docx?|odt|rtf)$/i, bad: "Please choose a Word file (.doc or .docx).",
    text: ["WORD to PDF Converter", "Convert Word documents to PDF.", "Supports DOC, DOCX, ODT and RTF."], opts: [],
    points: ["Keeps text and tables", "Marathi and Hindi fonts supported", "Up to 50 MB per file"] },
  { key: "pptpdf", p: "p2", url: "/to-pdf", go: "Convert to PDF", busy: "Converting…", dl: "Download PDF",
    kind: "PowerPoint", badge: "PPT", ext: ".pdf", accept: ".ppt,.pptx,.pps,.ppsx,.odp", exts: /\.(pptx?|ppsx?|odp)$/i, bad: "Please choose a PowerPoint file (.ppt or .pptx).",
    text: ["POWERPOINT to PDF Converter", "Convert PowerPoint slides to PDF.", "Supports PPT, PPTX, PPS, PPSX and ODP."], opts: [],
    points: ["One PDF page per slide", "Keeps layout and pictures", "Up to 50 MB per file"] },
  { key: "xlpdf", p: "x2", url: "/to-pdf", go: "Convert to PDF", busy: "Converting…", dl: "Download PDF",
    kind: "Excel", badge: "XLS", ext: ".pdf", accept: ".xls,.xlsx,.xlsm,.ods,.csv", exts: /\.(xlsx?|xlsm|ods|csv)$/i, bad: "Please choose an Excel file (.xls or .xlsx).",
    text: ["EXCEL to PDF Converter", "Convert Excel workbooks to PDF.", "Supports XLS, XLSX, XLSM, ODS and CSV."], opts: [],
    points: ["Every sheet becomes PDF pages", "Keeps formatting and numbers", "Up to 50 MB per file"] },
  { key: "audio", p: "au", url: "/audio-to-doc", go: "Convert to WORD", busy: "Working…", dl: "Download Word file",
    poll: true, slow: true, slowMsg: "Uploading your audio…",
    kind: "audio", badge: "AUD", ext: ".docx",
    accept: ".mp3,.wav,.m4a,.aac,.ogg,.oga,.opus,.flac,.wma,.webm,.mp4,.mpeg,.mpga,audio/*",
    exts: /\.(mp3|wav|m4a|aac|ogg|oga|opus|flac|wma|webm|mp4|mpeg|mpga)$/i,
    bad: "Please choose an audio file (MP3, WAV, M4A, etc.).",
    text: ["AUDIO to WORD Converter", "Turn a recording into an editable Word document with AI.", "Works with <b>Marathi, Hindi and English</b>."],
    opts: [{ name: "language", label: "Spoken language", choices: [["auto", "Detect automatically"], ["mr", "Marathi"], ["hi", "Hindi"], ["en", "English"]] },
           { name: "timestamps", label: "Time stamps", choices: [["no", "No: clean text only"], ["yes", "Yes: add [mm:ss] before each paragraph"]] }],
    points: ["MP3, WAV, M4A and more", "Up to 60 minutes", "Choose the language for best results"] }
];

function serverName(res, fallback) {
  const cd = res.headers.get("Content-Disposition") || "";
  let m = cd.match(/filename\*=UTF-8''([^;]+)/i);
  if (m) { try { return decodeURIComponent(m[1]); } catch (_) {} }
  m = cd.match(/filename="?([^";]+)"?/i);
  return m ? m[1] : fallback;
}

function makeTool(c) {
  const p = c.p, id = k => $(p + k);
  const optsHtml = c.opts.map(o => `<label>${o.label}<select id="${p}o_${o.name}">${o.choices.map(([v, t], i) => `<option value="${v}"${i === 0 ? " selected" : ""}>${t}</option>`).join("")}</select></label>`).join("");
  const sec = document.createElement("section");
  sec.className = "panel"; sec.id = "p-" + c.key; sec.hidden = true;
  sec.innerHTML = `
    <div class="drop" id="${p}drop">
      <div id="${p}pick"><button class="btn" id="${p}choose" type="button">Select ${c.kind || "PDF"} file</button><p class="hint">or drop ${c.kind || "PDF"} here</p></div>
      <div class="file" id="${p}file"><div class="badge">${c.badge || "PDF"}</div><div><div class="fname" id="${p}fname"></div><div class="fsize" id="${p}fsize"></div></div><button class="link" id="${p}remove" type="button">Remove</button></div>
      <div class="opts" id="${p}opts">${optsHtml}</div>
      <div class="actions" id="${p}actions"><button class="btn" id="${p}go" type="button">${c.go}</button></div>
      <div class="bar" id="${p}bar" aria-hidden="true"><i></i></div>
      <div class="status" id="${p}status" role="status" aria-live="polite"></div>
    </div>
    <div class="points">${c.points.map(t => `<span>${t}</span>`).join("")}</div>
    <input type="file" id="${p}input" accept="${c.accept || "application/pdf,.pdf"}" hidden>`;
  document.querySelector(".stage").appendChild(sec);

  let file = null;
  const say = (msg, err) => { id("status").className = "status" + (err ? " err" : ""); id("status").textContent = msg || ""; };
  const clearDl = () => { const d = id("dl"); if (d) d.remove(); id("go").style.display = ""; };
  function setFile(f) {
    if (!f) return;
    const okType = c.exts ? c.exts.test(f.name) : (f.type === "application/pdf" || /\.pdf$/i.test(f.name));
    if (!okType) { say(c.bad || "Please choose a PDF file.", true); return; }
    file = f;
    id("fname").textContent = f.name; id("fsize").textContent = fmt(f.size);
    id("pick").style.display = "none";
    ["file", "opts", "actions"].forEach(k => id(k).classList.add("show"));
    clearDl(); say("");
  }
  function reset() {
    file = null; id("input").value = "";
    id("pick").style.display = "";
    ["file", "opts", "actions"].forEach(k => id(k).classList.remove("show"));
    clearDl(); say("");
  }
  id("choose").onclick = () => id("input").click();
  id("input").onchange = () => setFile(id("input").files[0]);
  id("remove").onclick = reset;
  c.opts.forEach(o => { $(p + "o_" + o.name).onchange = clearDl; });
  const dz = id("drop");
  ["dragenter", "dragover"].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.add("over"); }));
  ["dragleave", "drop"].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.remove("over"); }));
  dz.addEventListener("drop", ev => setFile(ev.dataTransfer.files[0]));

  id("go").onclick = async () => {
    if (!file) return;
    const btn = id("go");
    btn.disabled = true; btn.textContent = c.busy;
    id("bar").classList.add("on");
    say(c.slow ? (c.slowMsg || "Working on your PDF. AI reading can take a few minutes for long files.") : "Converting your " + (c.kind || "PDF") + "…");
    try {
      const fd = new FormData();
      fd.append("file", file);
      c.opts.forEach(o => fd.append(o.name, $(p + "o_" + o.name).value));
      let res = await fetch(c.url, { method: "POST", body: fd });
      if (!res.ok) {
        let msg = "Conversion failed.";
        try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
        catch (_) { msg = "Server error (" + res.status + ")."; }
        throw new Error(msg);
      }
      if (c.poll) {   // long jobs: the server works in the background, we check its progress
        const { job_id } = await res.json();
        for (;;) {
          await new Promise(r => setTimeout(r, 2000));
          const sr = await fetch(c.url + "/status/" + job_id);
          if (!sr.ok) throw new Error("Lost the job on the server. Please upload again.");
          const s = await sr.json();
          if (s.status === "error") throw new Error(s.error || "Conversion failed.");
          if (s.status === "done") break;
          say(s.status === "queued" ? "Waiting in line… keep this page open." : "Transcribing… " + Math.round(s.progress * 100) + "%. Keep this page open.");
        }
        res = await fetch(c.url + "/file/" + job_id);
        if (!res.ok) throw new Error("Could not download the result. Please try again.");
      }
      const name = serverName(res, file.name.replace(/\.[^.]+$/, "") + (c.ext || ""));
      const note = res.headers.get("X-Note") || "";
      const count = +res.headers.get("X-Output-Count") || 0;
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.id = p + "dl"; a.className = "btn"; a.href = url; a.download = name;
      a.textContent = /\.zip$/i.test(name) ? "Download ZIP" : c.dl;
      btn.style.display = "none";
      id("actions").appendChild(a);
      say("Done." + (count > 1 ? " " + count + " images are ready." : "") + (note ? " " + note : ""));
      a.click();
    } catch (e) {
      say("Error: " + e.message, true);
    } finally {
      btn.disabled = false; btn.textContent = c.go;
      id("bar").classList.remove("on");
    }
  };
}
TOOLS.forEach(makeTool);

// ---------------- Sign PDF (DSC / .pfx) ----------------
const SIGN_URL = "/sign-pdf";
(function () {
  const sec = document.createElement("section");
  sec.className = "panel"; sec.id = "p-sign"; sec.hidden = true;
  sec.innerHTML = `
    <div class="drop" id="sgdrop">
      <div id="sgpick"><button class="btn" id="sgchoose" type="button">Select PDF file</button><p class="hint">or drop PDF here</p></div>
      <div id="sgwork" hidden>
        <div class="sgbar"><button class="link" id="sgprev" type="button">‹ Prev</button><b id="sgpg"></b><button class="link" id="sgnext" type="button">Next ›</button><button class="link" id="sgremove" type="button">Remove</button></div>
        <p class="hint" style="margin:0 0 12px">Drag the box to where the signature should go. Drag its corner to resize.</p>
        <div class="sgwrap" id="sgwrap"><canvas id="sgcv"></canvas><div class="sgbox" id="sgbox"><span>Sign here</span><i id="sgrs"></i></div></div>
        <div class="opts show" id="sgopts">
          <label>Certificate file (.pfx or .p12)<input type="file" id="sgcert" accept=".pfx,.p12"></label>
          <label>Certificate password<input type="password" id="sgpw" autocomplete="off"></label>
          <label>Reason (optional)<input type="text" id="sgreason" placeholder="e.g. I approve this document"></label>
        </div>
        <div class="actions show" id="sgactions"><button class="btn" id="sggo" type="button">Sign PDF</button></div>
      </div>
      <div class="bar" id="sgbar" aria-hidden="true"><i></i></div>
      <div class="status" id="sgstatus" role="status" aria-live="polite"></div>
    </div>
    <div class="points"><span>Signature you can verify in Adobe Reader</span><span>Certificate is used once, never stored</span><span>See the page before you sign</span></div>
    <input type="file" id="sginput" accept="application/pdf,.pdf" hidden>`;
  document.querySelector(".stage").appendChild(sec);

  const g = k => $("sg" + k);
  const say = (m, err) => { g("status").className = "status" + (err ? " err" : ""); g("status").textContent = m || ""; };
  let file = null, doc = null, pageNo = 1;

  async function render() {
    const pg = await doc.getPage(pageNo);
    const v1 = pg.getViewport({ scale: 1 });
    const scale = Math.min(1.5, 620 / v1.width);
    const vp = pg.getViewport({ scale });
    const cv = g("cv"), dpr = window.devicePixelRatio || 1;
    cv.width = vp.width * dpr; cv.height = vp.height * dpr;
    cv.style.width = vp.width + "px"; cv.style.height = vp.height + "px";
    await pg.render({ canvasContext: cv.getContext("2d"), viewport: pg.getViewport({ scale: scale * dpr }) }).promise;
    g("pg").textContent = "Page " + pageNo + " of " + doc.numPages;
    g("prev").disabled = pageNo <= 1; g("next").disabled = pageNo >= doc.numPages;
    const b = g("box"), w = vp.width, h = vp.height;   // keep the box inside the page
    if (!b.dataset.set) { b.style.width = w * .36 + "px"; b.style.height = h * .08 + "px"; b.style.left = w * .56 + "px"; b.style.top = h * .86 + "px"; b.dataset.set = "1"; }
    clampBox();
  }
  function clampBox() {
    const b = g("box"), W = g("cv").clientWidth, H = g("cv").clientHeight;
    const w = Math.min(b.offsetWidth, W), h = Math.min(b.offsetHeight, H);
    b.style.width = w + "px"; b.style.height = h + "px";
    b.style.left = Math.max(0, Math.min(W - w, b.offsetLeft)) + "px";
    b.style.top = Math.max(0, Math.min(H - h, b.offsetTop)) + "px";
  }
  function drag(el, onMove) {
    el.addEventListener("pointerdown", e => {
      e.preventDefault(); e.stopPropagation(); el.setPointerCapture(e.pointerId);
      const sx = e.clientX, sy = e.clientY;
      const mv = ev => onMove(ev.clientX - sx, ev.clientY - sy);
      const up = () => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); clampBox(); };
      el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up);
      onMove.start && onMove.start();
    });
  }
  const box = g("box"), rs = g("rs");
  let b0;
  const mvBox = (dx, dy) => { box.style.left = b0.l + dx + "px"; box.style.top = b0.t + dy + "px"; };
  mvBox.start = () => { b0 = { l: box.offsetLeft, t: box.offsetTop }; };
  const rsBox = (dx, dy) => { box.style.width = Math.max(60, b0.w + dx) + "px"; box.style.height = Math.max(26, b0.h + dy) + "px"; };
  rsBox.start = () => { b0 = { w: box.offsetWidth, h: box.offsetHeight }; };
  drag(box, mvBox); drag(rs, rsBox);

  async function setFile(f) {
    if (!f) return;
    if (f.type !== "application/pdf" && !/\.pdf$/i.test(f.name)) { say("Please choose a PDF file.", true); return; }
    if (!window.pdfjsLib) { say("The PDF viewer could not load. Check your internet connection and reload.", true); return; }
    say("Opening PDF…");
    try {
      pdfjsLib.GlobalWorkerOptions.workerSrc = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
      doc = await pdfjsLib.getDocument({ data: new Uint8Array(await f.arrayBuffer()) }).promise;
    } catch (e) { say("This PDF could not be opened. It may be damaged or password protected.", true); return; }
    file = f; pageNo = 1; delete box.dataset.set;
    g("pick").style.display = "none"; g("work").hidden = false;
    clearDl(); say("");
    await render();
  }
  function clearDl() { const d = g("dl"); if (d) d.remove(); g("go").style.display = ""; }
  function reset() {
    file = null; doc = null; g("input").value = ""; g("cert").value = ""; g("pw").value = "";
    g("pick").style.display = ""; g("work").hidden = true; clearDl(); say("");
  }
  g("choose").onclick = () => g("input").click();
  g("input").onchange = () => setFile(g("input").files[0]);
  g("remove").onclick = reset;
  g("prev").onclick = () => { if (pageNo > 1) { pageNo--; render(); } };
  g("next").onclick = () => { if (pageNo < doc.numPages) { pageNo++; render(); } };
  const dz = g("drop");
  ["dragenter", "dragover"].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.add("over"); }));
  ["dragleave", "drop"].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.remove("over"); }));
  dz.addEventListener("drop", ev => setFile(ev.dataTransfer.files[0]));

  g("go").onclick = async () => {
    const cert = g("cert").files[0];
    if (!file) return;
    if (!cert) { say("Please choose your certificate file (.pfx or .p12).", true); return; }
    if (!g("pw").value) { say("Please enter the certificate password.", true); return; }
    const btn = g("go"), W = g("cv").clientWidth, H = g("cv").clientHeight;
    btn.disabled = true; btn.textContent = "Signing…"; g("bar").classList.add("on");
    say("Signing your PDF…");
    try {
      const fd = new FormData();
      fd.append("file", file); fd.append("cert", cert); fd.append("password", g("pw").value);
      fd.append("reason", g("reason").value); fd.append("page", pageNo);
      fd.append("fx", box.offsetLeft / W); fd.append("fy", box.offsetTop / H);
      fd.append("fw", box.offsetWidth / W); fd.append("fh", box.offsetHeight / H);
      const res = await fetch(SIGN_URL, { method: "POST", body: fd });
      if (!res.ok) {
        let msg = "Signing failed.";
        try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
        catch (_) { msg = "Server error (" + res.status + ")."; }
        throw new Error(msg);
      }
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.id = "sgdl"; a.className = "btn"; a.href = url; a.download = file.name.replace(/\.pdf$/i, "") + "-signed.pdf";
      a.textContent = "Download signed PDF";
      btn.style.display = "none"; g("actions").appendChild(a);
      g("pw").value = "";
      say("Done. Your PDF is signed on page " + pageNo + ".");
      a.click();
    } catch (e) { say("Error: " + e.message, true); }
    finally { btn.disabled = false; btn.textContent = "Sign PDF"; g("bar").classList.remove("on"); }
  };
})();

// ---------------- Tabs ----------------
const TEXT = {
  word:  ["PDF to WORD Converter", "Convert standard and scanned PDFs into editable Word documents using AI.", "Works with <b>Marathi, Hindi and English</b>."],
  merge: ["Merge PDF files", "Combine PDFs into one document, in the order you want.", "Use the arrows to change the order."],
  split: ["Split PDF file", "Separate one PDF into several files, or pull out just the pages you need.", "Choose page ranges or split every N pages."],
  compress: ["Compress PDF file", "Reduce the file size of your PDF while keeping it readable.", "Great for emailing and uploading scanned documents."]
};
TEXT.sign = ["Sign PDF with DSC", "Preview your PDF, choose where to sign, and add your digital signature.", "Uses your .pfx / .p12 certificate."];
TOOLS.forEach(t => { TEXT[t.key] = t.text; });
const TITLES = { word: "PDF to Word", ppt: "PDF to PowerPoint", excel: "PDF to Excel", image: "PDF to Image", merge: "Merge PDF", split: "Split PDF", compress: "Compress PDF", sign: "Sign PDF", audio: "Audio to Word", jpgpdf: "JPG to PDF", wordpdf: "Word to PDF", pptpdf: "PowerPoint to PDF", xlpdf: "Excel to PDF" };
const CONVERT = ["word", "ppt", "excel", "image", "jpgpdf", "wordpdf", "pptpdf", "xlpdf"];

function setMenu(open) { $("dd").classList.toggle("open", open); $("ddbtn").setAttribute("aria-expanded", open ? "true" : "false"); }
$("ddbtn").onclick = e => { e.stopPropagation(); setMenu(!$("dd").classList.contains("open")); };
document.addEventListener("click", e => { if (!$("dd").contains(e.target)) setMenu(false); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && $("dd").classList.contains("open")) { setMenu(false); $("ddbtn").focus(); } });

function showTab() {
  const h = location.hash.slice(1);
  const m = TITLES[h] ? h : "word";
  Object.keys(TITLES).forEach(k => {
    $("p-" + k).hidden = k !== m;
    const a = $("t-" + k);
    if (k === m) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  $("ddbtn").classList.toggle("cur", CONVERT.includes(m));
  $("h1").textContent = TEXT[m][0];
  $("sub").textContent = TEXT[m][1];
  $("small").innerHTML = TEXT[m][2];
  document.title = TITLES[m] + " – SKAIDOC";
  setMenu(false);
}
window.addEventListener("hashchange", showTab);
showTab();

// ---------------- Merge ----------------
const minput = $("minput"), mdrop = $("mdrop"), mlist = $("mlist");
let mfiles = [];
const mStatus = (msg, err) => { $("mstatus").className = "status" + (err ? " err" : ""); $("mstatus").textContent = msg || ""; };

function addFiles(list) {
  const bad = [];
  for (const f of list) {
    if (f.type === "application/pdf" || /\.pdf$/i.test(f.name)) mfiles.push(f); else bad.push(f.name);
  }
  mStatus(bad.length ? "Skipped (not PDF): " + bad.join(", ") : "", !!bad.length);
  renderMerge();
}
function removeDownload() { const d = $("mdl"); if (d) d.remove(); $("mmerge").style.display = ""; }

function renderMerge() {
  removeDownload();
  mlist.innerHTML = "";
  mfiles.forEach((f, i) => {
    const li = document.createElement("li");
    li.innerHTML = '<div class="badge">PDF</div><div class="fname"></div>';
    const name = li.querySelector(".fname");
    name.textContent = f.name;
    const sz = document.createElement("div"); sz.className = "fsize"; sz.textContent = fmt(f.size); name.appendChild(sz);
    [["↑", "Move up", () => move(i, -1), i === 0], ["↓", "Move down", () => move(i, 1), i === mfiles.length - 1],
     ["✕", "Remove " + f.name, () => { mfiles.splice(i, 1); renderMerge(); }, false]].forEach(([t, label, fn, dis]) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "ic"; b.textContent = t; b.setAttribute("aria-label", label); b.disabled = dis; b.onclick = fn;
      li.appendChild(b);
    });
    mlist.appendChild(li);
  });
  const has = mfiles.length > 0;
  $("mpick").style.display = has ? "none" : "";
  mlist.classList.toggle("show", has);
  $("madd").classList.toggle("show", has);
  $("mactions").classList.toggle("show", has);
  $("mmerge").disabled = mfiles.length < 2;
  if (has && mfiles.length < 2) mStatus("Add at least one more PDF to merge.");
  else if (!statusIsError()) mStatus("");
}
const statusIsError = () => $("mstatus").classList.contains("err");
function move(i, d) { const j = i + d; if (j < 0 || j >= mfiles.length) return; [mfiles[i], mfiles[j]] = [mfiles[j], mfiles[i]]; renderMerge(); }

$("mchoose").onclick = $("maddbtn").onclick = () => minput.click();
minput.onchange = () => { addFiles([...minput.files]); minput.value = ""; };
["dragenter","dragover"].forEach(e => mdrop.addEventListener(e, ev => { ev.preventDefault(); mdrop.classList.add("over"); }));
["dragleave","drop"].forEach(e => mdrop.addEventListener(e, ev => { ev.preventDefault(); mdrop.classList.remove("over"); }));
mdrop.addEventListener("drop", ev => addFiles([...ev.dataTransfer.files]));

$("mmerge").onclick = async () => {
  if (mfiles.length < 2) return;
  const btn = $("mmerge");
  btn.disabled = true; btn.textContent = "Merging…";
  $("mbar").classList.add("on"); mStatus("Merging your PDFs…");
  try {
    const fd = new FormData();
    mfiles.forEach(f => fd.append(MERGE_FIELD, f));
    const res = await fetch(MERGE_URL, { method: "POST", body: fd });
    if (!res.ok) {
      let msg = "Merge failed.";
      try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
      catch (_) { msg = "Server error (" + res.status + ")."; }
      throw new Error(msg);
    }
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a");
    a.id = "mdl"; a.className = "btn"; a.href = url; a.download = "merged.pdf"; a.textContent = "Download merged PDF";
    btn.style.display = "none";
    $("mactions").appendChild(a);
    mStatus("Done. Your merged PDF is ready.");
    a.click();
  } catch (e) {
    mStatus("Error: " + e.message, true);
  } finally {
    btn.disabled = mfiles.length < 2; btn.textContent = "Merge PDF";
    $("mbar").classList.remove("on");
  }
};

// ---------------- Split ----------------
const sinput = $("sinput"), sdrop = $("sdrop");
let sfile = null;
const sStatus = (msg, err) => { $("sstatus").className = "status" + (err ? " err" : ""); $("sstatus").textContent = msg || ""; };

function sRemoveDownload() { const d = $("sdl"); if (d) d.remove(); $("ssplit").style.display = ""; }

function setSplitFile(f) {
  if (!f) return;
  if (f.type !== "application/pdf" && !/\.pdf$/i.test(f.name)) { sStatus("Please choose a PDF file.", true); return; }
  sfile = f;
  $("sfname").textContent = f.name;
  $("sfsize").textContent = fmt(f.size);
  $("spick").style.display = "none";
  $("sfile").classList.add("show");
  $("sopts").classList.add("show");
  $("sactions").classList.add("show");
  sRemoveDownload(); sStatus("");
}
function resetSplit() {
  sfile = null; sinput.value = "";
  $("spick").style.display = "";
  $("sfile").classList.remove("show");
  $("sopts").classList.remove("show");
  $("sactions").classList.remove("show");
  sRemoveDownload(); sStatus("");
}
function updateSplitMode() {
  const every = $("smode").value === "every";
  $("srange-wrap").hidden = every;
  $("sn-wrap").hidden = !every;
  sRemoveDownload();
}
$("smode").onchange = updateSplitMode;
$("srange").oninput = $("sn").oninput = sRemoveDownload;
$("schoose").onclick = () => sinput.click();
sinput.onchange = () => setSplitFile(sinput.files[0]);
$("sremove").onclick = resetSplit;
["dragenter","dragover"].forEach(e => sdrop.addEventListener(e, ev => { ev.preventDefault(); sdrop.classList.add("over"); }));
["dragleave","drop"].forEach(e => sdrop.addEventListener(e, ev => { ev.preventDefault(); sdrop.classList.remove("over"); }));
sdrop.addEventListener("drop", ev => setSplitFile(ev.dataTransfer.files[0]));

$("ssplit").onclick = async () => {
  if (!sfile) return;
  const mode = $("smode").value;
  if (mode !== "every" && !$("srange").value.trim()) { sStatus("Enter the pages to split, e.g. 1-3, 5.", true); return; }
  const btn = $("ssplit");
  btn.disabled = true; btn.textContent = "Splitting…";
  $("sbar").classList.add("on"); sStatus("Splitting your PDF…");
  try {
    const fd = new FormData();
    fd.append("file", sfile);
    fd.append("mode", mode);
    fd.append("ranges", $("srange").value);
    fd.append("every", $("sn").value || "1");
    const res = await fetch(SPLIT_URL, { method: "POST", body: fd });
    if (!res.ok) {
      let msg = "Split failed.";
      try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
      catch (_) { msg = "Server error (" + res.status + ")."; }
      throw new Error(msg);
    }
    const count = +res.headers.get("X-Output-Count") || 1;
    const isZip = (res.headers.get("Content-Type") || "").includes("zip");
    const base = sfile.name.replace(/\.pdf$/i, "");
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a");
    a.id = "sdl"; a.className = "btn"; a.href = url;
    a.download = isZip ? base + "_split.zip" : base + (mode === "extract" ? "_extracted.pdf" : "_split.pdf");
    a.textContent = isZip ? "Download ZIP" : "Download PDF";
    btn.style.display = "none";
    $("sactions").appendChild(a);
    sStatus("Done. " + count + (count === 1 ? " file is" : " files are") + " ready.");
    a.click();
  } catch (e) {
    sStatus("Error: " + e.message, true);
  } finally {
    btn.disabled = false; btn.textContent = "Split PDF";
    $("sbar").classList.remove("on");
  }
};

// ---------------- Compress ----------------
const cinput = $("cinput"), cdrop = $("cdrop");
let cfile = null;
const cStatus = (msg, err) => { $("cstatus").className = "status" + (err ? " err" : ""); $("cstatus").textContent = msg || ""; };
function cRemoveDownload() { const d = $("cdl"); if (d) d.remove(); $("ccompress").style.display = ""; }

function setCompressFile(f) {
  if (!f) return;
  if (f.type !== "application/pdf" && !/\.pdf$/i.test(f.name)) { cStatus("Please choose a PDF file.", true); return; }
  cfile = f;
  $("cfname").textContent = f.name;
  $("cfsize").textContent = fmt(f.size);
  $("cpick").style.display = "none";
  $("cfile").classList.add("show");
  $("copts").classList.add("show");
  $("cactions").classList.add("show");
  cRemoveDownload(); cStatus("");
}
function resetCompress() {
  cfile = null; cinput.value = "";
  $("cpick").style.display = "";
  $("cfile").classList.remove("show");
  $("copts").classList.remove("show");
  $("cactions").classList.remove("show");
  cRemoveDownload(); cStatus("");
}
$("clevel").onchange = cRemoveDownload;
$("cchoose").onclick = () => cinput.click();
cinput.onchange = () => setCompressFile(cinput.files[0]);
$("cremove").onclick = resetCompress;
["dragenter","dragover"].forEach(e => cdrop.addEventListener(e, ev => { ev.preventDefault(); cdrop.classList.add("over"); }));
["dragleave","drop"].forEach(e => cdrop.addEventListener(e, ev => { ev.preventDefault(); cdrop.classList.remove("over"); }));
cdrop.addEventListener("drop", ev => setCompressFile(ev.dataTransfer.files[0]));

$("ccompress").onclick = async () => {
  if (!cfile) return;
  const btn = $("ccompress");
  btn.disabled = true; btn.textContent = "Compressing…";
  $("cbar").classList.add("on"); cStatus("Compressing your PDF…");
  try {
    const fd = new FormData();
    fd.append("file", cfile);
    fd.append("level", $("clevel").value);
    const res = await fetch(COMPRESS_URL, { method: "POST", body: fd });
    if (!res.ok) {
      let msg = "Compression failed.";
      try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); }
      catch (_) { msg = "Server error (" + res.status + ")."; }
      throw new Error(msg);
    }
    const before = +res.headers.get("X-Original-Size") || cfile.size;
    const blob = await res.blob();
    const after = blob.size;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.id = "cdl"; a.className = "btn"; a.href = url;
    a.download = cfile.name.replace(/\.pdf$/i, "") + "_compressed.pdf";
    a.textContent = "Download compressed PDF";
    btn.style.display = "none";
    $("cactions").appendChild(a);
    const pct = Math.round((1 - after / before) * 100);
    cStatus(pct > 0
      ? "Done. Reduced from " + fmt(before) + " to " + fmt(after) + " (" + pct + "% smaller)."
      : "This file is already well optimized, so its size did not change. Try the Extreme level for more savings.");
    a.click();
  } catch (e) {
    cStatus("Error: " + e.message, true);
  } finally {
    btn.disabled = false; btn.textContent = "Compress PDF";
    $("cbar").classList.remove("on");
  }
};
</script>
</body>
</html>
