// SWCCG Card Maker — browser UI. Edits a card "spec" (same JSON the batch tools use) and asks the render service
// for a preview image. No build step, no dependencies.
"use strict";
const API = new URL("api/", location.href.replace(/[^/]*$/, "")).href;   // /cardmaker/api/
const $ = (s, el = document) => el.querySelector(s);
const form = $("#form");
let spec = null, opts = null, renderSeq = 0, timer = null;

const STAT_DEFAULTS = {
  Character: [["POWER", "1"], ["ABILITY", "1"]], Starfighter: [["POWER", "1"], ["MANEUVER", "1"], ["HYPERSPEED", "1"]],
  Starship: [["POWER", "1"], ["ARMOR", "1"], ["HYPERSPEED", "1"]], Vehicle: [["POWER", "1"], ["MANEUVER", "1"], ["LANDSPEED", "1"]],
  Creature: [["FEROCITY", "1"]],
};
const BANNER = s => ({ "Character": "", "Site": "", "System": "", "Objective": "", "Epic Event": "", "Admiral's Order": "" }[s] ?? s.toUpperCase());

async function j(url, init) {
  const r = await fetch(url, init);
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).error || m; } catch (_) {} throw new Error(m); }
  return r.json();
}

function fillSelect(sel, values, labeler = v => v ?? "— none —") {
  sel.innerHTML = "";
  for (const v of values) { const o = document.createElement("option"); o.value = v ?? ""; o.textContent = labeler(v); sel.appendChild(o); }
}

function checks(el, names, selected, prefix) {
  el.innerHTML = "";
  for (const n of names) {
    const id = prefix + n; const l = document.createElement("label");
    l.innerHTML = `<input type="checkbox" id="${id}" value="${n}" ${selected.includes(n) ? "checked" : ""}> ${n.replace(/-/g, " ")}`;
    el.appendChild(l);
  }
}

function statsUI(stats) {
  const box = $("#stats"); box.innerHTML = "";
  (stats || []).forEach(([k, v], i) => {
    const r = document.createElement("div"); r.className = "row";
    r.innerHTML = `<input aria-label="stat label" value="${esc(k)}"><input aria-label="stat value" maxlength="5" value="${esc(v)}"><button type="button" title="remove" aria-label="remove stat">×</button>`;
    r.querySelector("button").onclick = () => { r.remove(); changed(); };
    box.appendChild(r);
  });
}
const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

function artUI(data) {
  const box = $("#artChoices"); box.innerHTML = "";
  const a = spec.art || { kind: "none" };
  const add = (key, label, img) => {
    const l = document.createElement("label");
    const on = (key === "pc" || key === "orig" || key === "x4") ? (a.kind === "library" && (a.version || "orig") === key) : a.kind === key;
    l.innerHTML = `${img ? `<img src="${img}" alt="" loading="lazy">` : ""}<input type="radio" name="artpick" value="${key}" ${on ? "checked" : ""}> ${label}`;
    box.appendChild(l);
  };
  const u = (data && data.art_urls) || {};
  if (u.pc) add("pc", "Players Committee", u.pc);
  if (u.orig) add("orig", "Printed art", u.orig);
  if (u.x4) add("x4", "AI 4× upscale", u.x4);
  if (spec.gempId) add("scan", "Card's own scan");
  if (a.kind === "ovs" || ((data && data.art_sources) || []).includes("ovs")) add("ovs", "Remaster art (as published)");
  if (a.kind === "upload") add("upload", "Your picture", a.data);
  $("#fZoom").value = a.zoom ?? 1; $("#fX").value = a.fx ?? 0.5; $("#fY").value = a.fy ?? 0.5;
  add("none", "No art");
}

function readForm() {
  const fd = new FormData(form);
  const s = { ...spec };
  for (const k of ["side", "slip_type", "title", "card_type", "destiny", "deploy", "forfeit", "lore", "game_text", "dark_text",
                   "title_back", "game_text_back", "caption", "credit_strip", "number", "parsec", "credits", "copyright", "style", "shield_style", "margin_left", "margin_right", "expansion_style", "errata_mark", "border", "language", "podracer_flag"]) {
    const v = fd.get(k); if (v !== null) s[k] = v;
  }
  // rev 116: the paint of another kind of card mixed into the frame, "red:cut" (paint_mix.py)
  { const p = fd.get("mix_paint"), w = fd.get("mix_shape"); const u = fd.get("mix_under") || ""; if (p) s.paint_mix = (p + ":" + (w || "") + ":" + u).replace(/:+$/, ""); else if (p !== null) delete s.paint_mix; }
  if (fd.get("shield_paint")) s.shield_paint = fd.get("shield_paint"); else delete s.shield_paint;
  if (fd.get("frame_wear")) s.frame_wear = fd.get("frame_wear"); else delete s.frame_wear;   // rev 117
  if (fd.get("slip_frame")) s.slip_frame = fd.get("slip_frame"); else delete s.slip_frame;   // rev 122
  if (fd.get("frame_tone")) s.frame_tone = fd.get("frame_tone"); else delete s.frame_tone;   // rev 118
  if (fd.get("caption_color")) s.caption_color = fd.get("caption_color"); else delete s.caption_color;
  delete s.mix_paint; delete s.mix_shape; delete s.mix_under;
  if (s.language === "en") delete s.language;   // rev 77: printing language (lang_ja.py); English is the default
  // maker's mark (swccg-guild/work#1306): " · swccg.com 2026" (+ " · ES") at the end of the legal line; off by default
  if (fd.get("maker_mark")) {
    s.maker_mark = true;
    for (const k of ["maker_mark_text", "maker_mark_lang"]) { const v = (fd.get(k) || "").trim(); if (v) s[k] = v; else delete s[k]; }
  } else { delete s.maker_mark; delete s.maker_mark_text; delete s.maker_mark_lang; }
  s.printed_breaks = !!fd.get("printed_breaks"); if (!s.printed_breaks) delete s.printed_breaks;
  // rev 77 printing variants: Eriadu's white dot, Lando In Millennium Falcon's thick forfeit border, Reflections foil
  if ((fd.get("bullet_colour") || "red") === "red") delete s.bullet_colour; else s.bullet_colour = fd.get("bullet_colour");
  { const n = parseFloat(fd.get("forfeit_box_border")); if (n > 0) s.forfeit_box_border = Math.min(40, n); else delete s.forfeit_box_border; }
  if (fd.get("foil")) s.foil = true; else delete s.foil;
  s.decipher_print = !!fd.get("decipher_print");   // Rev 84: Decipher's title setting and frame ink (Effects / Interrupts)
  // PC label (Bill 2026-11-01): one free label with a position preset; the errata mark has its own field (errata_mark)
  const lt = (fd.get("label_text") || "").trim();
  s.labels = lt ? [{ preset: fd.get("label_preset") || "concept", text: lt }] : [];
  delete s.label_text; delete s.label_preset;
  // manual text size adjust (+/- px from the largest size that fits; Bill 2026-11-01)
  for (const k of ["text_adjust", "lore_adjust"]) { const n = parseFloat(fd.get(k)); if (n) s[k] = Math.max(-20, Math.min(20, n)); else delete s[k]; }
  const mk = $("#setMark").value;   // "", "ovs:N", "pc:N", "vb:N"
  s.virtual_set = mk === "ovs:DS" ? "DS" : mk.startsWith("ovs:") ? +mk.slice(4) : null;
  s.set_mark = /^(pc|vb):/.test(mk) ? mk : null;
  s.affiliation = fd.get("affiliation") || null;
  s.expansion = fd.get("expansion") || null;
  s.scomp = !!fd.get("scomp");
  s.wide = !!fd.get("wide") && WIDE_OK(s);
  s.stats = [...$("#stats").querySelectorAll(".row")].map(r => [...r.querySelectorAll("input")].map(i => i.value)).filter(([k]) => k.trim());
  s.icons = [...$("#icons").querySelectorAll("input:checked")].map(i => i.value);
  if (isLoc(s)) {
    const li = [...$("#locicons").querySelectorAll("input:checked")].map(i => i.value);
    s.light_icons = li; s.dark_icons = li;
    s.light_force_count = +fd.get("light_force_count") || 0; s.dark_force_count = +fd.get("dark_force_count") || 0;
    s.light_force = s.light_force_count > 0; s.dark_force = s.dark_force_count > 0;
    s.card_type = (s.title || "").toUpperCase();   // a location's banner is its title
  }
  if (s.slip_type === "Character") s.card_type = "";
  const pick = form.querySelector("input[name=artpick]:checked");
  if (pick) {
    const k = pick.value;
    if (k === "pc" || k === "orig" || k === "x4") s.art = { kind: "library", gempId: (spec.art && spec.art.kind === "library" && spec.art.gempId) || (lastData && lastData.spec && lastData.spec.art && lastData.spec.art.kind === "library" && lastData.spec.art.gempId) || s.gempId, version: k };   // Virtual Legacy: the Decipher card's art
    else if (k === "upload") s.art = { ...spec.art, zoom: +$("#fZoom").value, fx: +$("#fX").value, fy: +$("#fY").value };
    else s.art = { kind: k, gempId: (k === "scan" && spec.art && spec.art.kind === "scan" && spec.art.gempId) || s.gempId };   // rev 77: a scan picked as the first picture of a split window
  }
  // rev 77: Podracer pilot flag: one of the five printed flags, or the uploaded image (podracer_flag_data)
  if (s.slip_type !== "Podracer") { delete s.podracer_flag; delete s.podracer_flag_data; }
  else if (s.podracer_flag !== "own") delete s.podracer_flag_data;
  else if (!s.podracer_flag_data) s.podracer_flag = "";
  if (!s.podracer_flag) delete s.podracer_flag;
  if (s.deploy === "" && s.forfeit === "") { delete s.deploy; delete s.forfeit; }
  // rev 77: two-sided Objectives — which face to preview / export, and the back face's picture
  delete s.art_back_kind;
  if (s.slip_type === "Objective" || s.back_card) {   // rev 112: also a card that flips into another card (The Mythrol)
    s.face = fd.get("face") === "back" ? "back" : "front";
    const ab = fd.get("art_back_kind") || "scan";
    if (ab === "upload" && spec.art_back && spec.art_back.kind === "upload") s.art_back = spec.art_back;   // from an imported card JSON
    else s.art_back = { kind: ab === "upload" ? "scan" : ab, gempId: s.gempId };
    if (s.face === "front") delete s.face;   // a front render keeps the spec it always had (same cache key)
  } else { delete s.face; }
  readSplit(s);
  return s;
}

// ---------- split art (rev 77): a second picture beside the first, divided by the Reflections II combo stripe ----------
function readSplit(s) {
  const a2 = spec && spec.art2;
  if (!$("#splitArt").checked || !a2 || a2.kind === "none") { delete s.art2; delete s.split; return; }
  if (a2.kind !== "upload") {
    const v = $("#art2Ver").value;
    s.art2 = v === "scan" ? { kind: "scan", gempId: a2.gempId } : { kind: "library", gempId: a2.gempId, version: v };
  } else s.art2 = a2;
  const fit = n => ({ zoom: +$(`#s${n}Zoom`).value, fx: +$(`#s${n}X`).value, fy: +$(`#s${n}Y`).value });
  const sp = { angle: +$("#sAngle").value || 60, x: +$("#sPos").value, fit1: fit(1), fit2: fit(2), texture: $("#sTexture").value };
  const w = $("#sWidth").value; if (w !== "") sp.width = Math.max(0, Math.min(200, +w));
  const c = $("#sColor").value; if (c) sp.color = c === "custom" ? $("#sCustom").value : c;
  s.split = sp;
}
function splitUI(s) {
  const a2 = s.art2 && s.art2.kind !== "none" ? s.art2 : null;
  $("#splitArt").checked = !!(a2 || s.no_lore_box);
  $("#art2Box").hidden = !$("#splitArt").checked;
  const sp = s.split || {}, f1 = sp.fit1 || {}, f2 = sp.fit2 || {};
  $("#s1Zoom").value = f1.zoom ?? 1; $("#s1X").value = f1.fx ?? 1; $("#s1Y").value = f1.fy ?? 0.5;
  $("#s2Zoom").value = f2.zoom ?? 1; $("#s2X").value = f2.fx ?? 0; $("#s2Y").value = f2.fy ?? 0.5;
  $("#sAngle").value = sp.angle ?? 60; $("#sPos").value = sp.x ?? 0.508; $("#sWidth").value = sp.width ?? "";
  const col = sp.color || "";
  $("#sColor").value = !col || ["silver", "red", "none"].includes(col) ? col : "custom";
  if (/^#[0-9a-f]{6}$/i.test(col)) $("#sCustom").value = col;
  $("#sTexture").value = sp.texture || "bevel";
  $("#art2Ver").value = a2 ? (a2.kind === "scan" ? "scan" : (a2.version || "orig")) : "orig";
  $("#art2Ver").disabled = !!(a2 && a2.kind === "upload");
  if (!a2) $("#art2Card").value = "";
  $("#art1Card").value = "";
  art2Shown(a2);
}
async function art2Shown(a2) {
  const box = $("#art2Shown"); box.hidden = !a2;
  if (!a2) return;
  const img = box.querySelector("img"), lbl = box.querySelector("span");
  if (a2.kind === "upload") { img.src = a2.data; lbl.textContent = "Your picture"; return; }
  lbl.textContent = a2.gempId; img.removeAttribute("src");
  try {
    const d = await j(API + "card/" + encodeURIComponent(a2.gempId));
    lbl.textContent = `${d.spec.title} (${a2.gempId})`;
    if (d.art_urls && (d.art_urls.pc || d.art_urls.orig)) img.src = d.art_urls.pc || d.art_urls.orig;
  } catch (_) { lbl.textContent = a2.gempId + " (unknown card)"; }
}
let a2Timer = null;
async function cardId(q) {   // a GEMP id as typed, or the first card whose title matches
  q = q.trim(); if (!q) return null;
  if (/^\w+_\w+$/.test(q)) return q;
  const list = await j(API + "search?q=" + encodeURIComponent(q) + "&limit=1"); return list.length ? list[0].gempId : null;
}
$("#art1Card").addEventListener("input", e => { e.stopPropagation(); $("#art2Card").dispatchEvent(new CustomEvent("suggest", { detail: e.target.value })); });
$("#art1Card").addEventListener("change", async e => {
  e.stopPropagation();
  const g = await cardId(e.target.value); if (!g) return;
  const d = await j(API + "card/" + encodeURIComponent(g));
  const lib = (d.art_sources || []).includes("library");
  spec = readForm(); spec.art = lib ? { kind: "library", gempId: d.spec.art.gempId, version: d.spec.art.version || "orig" } : { kind: "scan", gempId: g };
  artUI({ art_urls: d.art_urls }); changed();
});
$("#art2Card").addEventListener("suggest", e => suggest(e.detail));
function suggest(v) {
  const q = (v || "").trim(); clearTimeout(a2Timer);
  if (q.length < 2) return;
  a2Timer = setTimeout(async () => {
    const list = await j(API + "search?q=" + encodeURIComponent(q) + "&limit=20");
    $("#art2List").innerHTML = list.map(c => `<option value="${esc(c.gempId)}">${esc(c.title)} · ${esc(c.set)}</option>`).join("");
  }, 250);
}
$("#art2Card").addEventListener("input", e => { e.stopPropagation(); suggest(e.target.value); });
$("#art2Card").addEventListener("change", async e => {
  e.stopPropagation();
  const q = await cardId(e.target.value); if (!q) return;
  spec = readForm(); spec.art2 = { kind: $("#art2Ver").value === "scan" ? "scan" : "library", gempId: q, version: $("#art2Ver").value === "scan" ? undefined : $("#art2Ver").value };
  $("#art2Ver").disabled = false; art2Shown(spec.art2); changed();
});
$("#art2File").onchange = e => readFile(e.target, d => { spec = readForm(); spec.art2 = { kind: "upload", data: d }; $("#art2Ver").disabled = true; art2Shown(spec.art2); e.target.value = ""; changed(); });
$("#art2Clear").onclick = () => { spec.art2 = { kind: "none" }; $("#art2Card").value = ""; $("#art2Ver").disabled = false; art2Shown(null); changed(); };
$("#splitArt").addEventListener("change", e => { $("#art2Box").hidden = !e.target.checked; });
$("#splitReset").onclick = () => { const s = readForm(); splitUI({ ...s, split: {} }); changed(); };
// wide (landscape) layouts: Reflections Gold Interrupts / Effects (both sides); Dark Side weapons (Bardez has only DS)
const WIDE_OK = s => /Interrupt|Effect/.test(s.slip_type || "") || (/Weapon/.test(s.slip_type || "") && s.side === "Dark");
const isLoc = s => s.slip_type === "Site" || s.slip_type === "System";

function writeForm(s, data) {
  spec = s;
  for (const el of form.elements) {
    if (!el.name || el.type === "file" || el.type === "radio") continue;
    if (el.type === "checkbox") el.checked = !!s[el.name];
    else el.value = s[el.name] ?? "";
  }
  if (!s.style) form.elements.style.value = "decipher";
  if (!s.language) form.elements.language.value = "en";
  if (!s.expansion_style) form.elements.expansion_style.value = "pc";   // the PC's spheres by default (Bill 2026-11-01)
  form.elements.face.value = s.face === "back" ? "back" : "front";
  const abk = (s.art_back && s.art_back.kind) || "scan";
  form.elements.art_back_kind.value = ["scan", "none", "front", "upload"].includes(abk) ? abk : "scan";
  if (!s.border) form.elements.border.value = "black";   // rev 76: white for Unlimited / Revised / Anthology printings
  if (!s.bullet_colour) form.elements.bullet_colour.value = "red";   // rev 77
  if (!s.forfeit_box_border) form.elements.forfeit_box_border.value = "";   // rev 77
  if (s.decipher_print === undefined) {   // Rev 84: a spec saved before: a Decipher set's own card or a new one (no PC mark)
    const sid = String((s.source || {}).set || "").trim();   // same rule as adapter.decipher_print (DECIPHER_SETS)
    const dec = !sid || /^([1-9]|1[0-4]|10[1-4]|106|108|109|11[0-2])$/.test(sid);
    form.elements.decipher_print.checked = s.style !== "ovs" && !s.set_mark && !s.virtual_set && (s.language || "en") === "en" && dec;
  }
  if (s.podracer_flag_data) form.elements.podracer_flag.value = "own";   // rev 77: an uploaded pilot flag
  const lb = (s.labels || [])[0] || {};
  form.elements.label_text.value = lb.text || ""; form.elements.label_preset.value = lb.preset || "concept";
  form.elements.text_adjust.value = s.text_adjust || 0; form.elements.lore_adjust.value = s.lore_adjust || 0;
  if (!s.shield_style) form.elements.shield_style.value = s.style === "ovs" ? "fade" : "decipher";
  $("#setMark").value = s.set_mark || (s.virtual_set ? "ovs:" + s.virtual_set : "");
  form.elements.light_force_count.value = s.light_force_count ?? (s.light_force ? 1 : 0);
  form.elements.dark_force_count.value = s.dark_force_count ?? (s.dark_force ? 1 : 0);
  statsUI(s.stats);
  checks($("#icons"), opts.icons, s.icons || [], "ic-");
  checks($("#locicons"), opts.loc_icons, s.light_icons || [], "li-");
  artUI(data);
  splitUI(s);
  layoutFor(s);
}

function mixUI(s) {   // rev 116: paints and shapes of the card's side; kept when the other side has them too
  const side = s.side === "Dark" ? "Dark" : "Light", c = (opts.paint_mix || {})[side]; if (!c) return;
  const [p, w, u] = String(s.paint_mix || "").split(":");
  const fill = (el, first, rows, v) => { el.innerHTML = ""; for (const [k, t] of [["", first], ...rows]) { const o = document.createElement("option"); o.value = k; o.textContent = t; el.appendChild(o); }
    el.value = rows.some(r => r[0] === v) ? v : ""; };
  fill(form.elements.mix_paint, "None", c.paints, p); fill(form.elements.mix_shape, "As usual", c.shapes, w);
  form.elements.mix_under.value = u || ""; $(".mixunder").hidden = side !== "Light" || !p;
  $(".mixonly").hidden = !/Character|Effect|Interrupt|Weapon|Device|Star|Vehicle|Shield/.test(s.slip_type || "") || !!s.wide;
  $(".mixshape").style.visibility = p ? "visible" : "hidden";
  $(".mixshieldonly").hidden = !(side === "Light" && /Shield/.test(s.slip_type || ""));
  { const el = form.elements.frame_wear, kin = [/Effect|Interrupt/, /Weapon|Device/, /Star|Vehicle|Capital/].find(k => k.test(s.slip_type || "") && !/Shield/.test(s.slip_type));
    for (const o of el.options) o.hidden = !!o.value && !(kin && kin.test(o.textContent));
    $(".wearonly").hidden = side !== "Light" || !kin; el.value = s.frame_wear || ""; }
  { const el = form.elements.frame_tone, k = s.slip_type === "Character" && side === "Dark" ? "purple-grey" : s.slip_type === "Epic Event" && side === "Light" ? "purple-foot" : "";   // rev 118
    for (const o of el.options) o.hidden = !!o.value && o.value !== k;
    $(".toneonly").hidden = !k; el.value = s.frame_tone === k ? k : ""; }
  form.elements.caption_color.value = s.caption_color || "";
  { const el = form.elements.slip_frame, k = side !== "Light" ? "" : /Mission/.test(s.slip_type || "") ? "mission" : /Character|Effect|Interrupt|Weapon|Device|Star|Vehicle|Capital|Shield/.test(s.slip_type || "") ? "first" : "";   // rev 122
    for (const o of el.options) o.hidden = !!o.value && o.value !== k;
    $(".firstonly").hidden = !k; el.value = s.slip_frame === k ? k : ""; }
  form.elements.shield_paint.value = s.shield_paint || "";
}

function layoutFor(s) {
  mixUI(s);
  const loc = isLoc(s), obj = s.slip_type === "Objective", two = obj || !!s.back_card, ch = s.slip_type === "Character";
  document.querySelectorAll(".loconly").forEach(e => e.hidden = !loc);
  document.querySelectorAll(".objonly").forEach(e => e.hidden = !two);
  document.querySelectorAll(".objtext").forEach(e => e.hidden = !obj);
  $(".loclight").hidden = loc; $(".locdark").hidden = !loc;
  $(".aff").style.visibility = ch ? "visible" : "hidden";
  $(".wideonly").hidden = !WIDE_OK(s);
  $(".shieldonly").hidden = !/Shield/.test(s.slip_type || "");
  $(".podonly").hidden = s.slip_type !== "Podracer";
  $(".rgonly").style.visibility = /Interrupt|Effect/.test(s.slip_type || "") ? "visible" : "hidden";
  $(".widelbl").textContent = /Weapon/.test(s.slip_type || "") ? "Wide layout (as Maul's Double-Bladed Lightsaber)" : "Reflections Gold wide layout";
  $("#frameBox").hidden = !(s.art && s.art.kind === "upload");
  $(".lorebox").hidden = /Jedi Test|Admiral|Epic/.test(s.slip_type);
  $(".banner").style.visibility = (ch || loc) ? "hidden" : "visible";
  document.querySelectorAll(".df").forEach(e => e.style.visibility = (loc || /Interrupt|Effect|Objective|Epic|Admiral|Shield/.test(s.slip_type)) ? "hidden" : "visible");
}

function changed() {
  const s = readForm();
  layoutFor(s);
  spec = s;
  schedule();
}

async function renderBlob(s, size, format) {
  const r = await fetch(API + "render", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ spec: s, size, format }) });
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).error; } catch (_) {} throw new Error(m); }
  if (size === "preview") { try { boxes = JSON.parse(r.headers.get("X-Piece-Boxes") || "{}"); } catch (_) { boxes = {}; } }
  return r.blob();
}

// ---------- preview updates: auto (default) or on demand; one render at a time, always of the latest edit ----------
const auto = true;   // always live (Bill 2026-10-15): no manual-rebuild mode
let busy = false, again = false, dirty = false, failed = false;
function status() {
  const st = $("#status"), btn = $("#updateBtn");
  st.dataset.state = failed ? "err" : busy ? "busy" : dirty ? "pending" : "ok";
  st.querySelector(".txt").textContent = failed ? "Couldn't update the preview" : busy || dirty ? "Updating preview…" : "Preview up to date";
  btn.hidden = !failed;
  $("#card").classList.toggle("stale", dirty || busy);
}
function schedule() {   // something changed
  dirty = true; record(); status();
  clearTimeout(timer);
  if (auto) timer = setTimeout(preview, 350);
}
async function preview() {
  clearTimeout(timer);
  if (busy) { again = true; return; }        // a render is running: do the latest edit right after it
  busy = true; dirty = false; again = false; failed = false; status(); $("#err").hidden = true;
  const seq = ++renderSeq;
  try {
    const b = await renderBlob(spec, "preview", "webp");
    if (seq === renderSeq) {
      const img = $("#card"); const old = img.src; img.src = URL.createObjectURL(b); if (old.startsWith("blob:")) URL.revokeObjectURL(old);
      await img.decode().catch(() => {});
      piecesUI(); drawSel();
    }
  } catch (e) { failed = true; $("#err").textContent = "Could not render: " + e.message; $("#err").hidden = false; }
  finally {
    busy = false; status();
    if (again || (dirty && auto)) { again = false; dirty = true; preview(); }
    else { $("#ghost").hidden = true; $("#dragfrom").hidden = true; }   // the render now shows the latest edit
  }
}

async function download(size) {
  const btn = size === "master" ? $("#dlMaster") : $("#dlHolo"); const t = btn.textContent; btn.textContent = "Rendering…"; btn.disabled = true;
  try {
    const b = await renderBlob(spec, size, "png");
    const a = document.createElement("a"); a.href = URL.createObjectURL(b);
    a.download = (spec.title || "card").replace(/[•<>:"/\\|?*]+/g, "").trim().replace(/\s+/g, "_") + (spec.face === "back" ? "_back" : "") + (size === "master" ? "_600dpi" : "") + ".png";
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  } catch (e) { alert("Download failed: " + e.message); }
  finally { btn.textContent = t; btn.disabled = false; }
}

// rev 84 (Decipher printed text): an errata'd Decipher card carries Decipher's printed fields (dc_printed) and the errata
// ones (dc_errata); "As Decipher printed it" shows the printed text, off shows the errata. A field the user changed is kept.
function dcSwap(s, on) {
  if (!s || !s.dc_printed) return s;
  const from = on ? (s.dc_errata || {}) : s.dc_printed, to = on ? s.dc_printed : (s.dc_errata || {}), r = { ...s };
  for (const k of Object.keys(s.dc_printed)) {
    if (JSON.stringify(r[k] ?? null) !== JSON.stringify(from[k] ?? null)) continue;
    if (to[k] === null || to[k] === undefined) delete r[k]; else r[k] = JSON.parse(JSON.stringify(to[k]));
  }
  return r;
}

async function loadCard(gid, version) {
  if ($("#browse").hidden) $("#results").hidden = true;   // browsing: keep the set list open to click through
  const data = await j(API + "card/" + encodeURIComponent(gid) + (version ? "?version=" + encodeURIComponent(version) : ""));
  if (data.spec && data.spec.decipher_print) data.spec = dcSwap(data.spec, true);   // rev 84: Decipher's printed text
  lastData = data; writeForm(data.spec, data);
  history.replaceState(null, "", "#card=" + gid + (version ? "&version=" + encodeURIComponent(version) : "")); resetHistory(); preview();
  versionUI(gid, data);
}

// Virtual Legacy cards: every published game-text version (STANDARD rev 71), rendered on the card's own Virtual Block template
function versionUI(gid, data) {
  const vs = (data && data.versions) || [];
  $("#versionRow").hidden = !vs.length;
  if (!vs.length) return;
  const sel = $("#versionPick"); sel.innerHTML = "";
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = "Card data text (the PC's latest)"; sel.appendChild(o0);
  for (const v of vs) {
    const o = document.createElement("option"); o.value = v.id;
    o.textContent = `${v.code || v.label || v.kind}${v.date ? " · " + v.date : ""}${v.latest ? " · latest" : ""}${v.gemp ? " · GEMP " + v.gemp : ""}${v.icons_missing ? " · icons to add" : ""}`;
    sel.appendChild(o);
  }
  sel.value = (data.version && data.version.id) || "";
  const held = (data.version_notes || []).map(n => `${n.date || "undated"}: ${n.change || "capitals / punctuation"}`).join("; ");
  $("#versionNote").textContent = (data.warning || (data.version ? `Text of version ${data.version.code || data.version.id}; edit any field to make your own.` : ""))
    + (held ? ` Not listed (capitals / punctuation only, waiting on Bill's ruling): ${held}.` : "");
  sel.onchange = () => loadCard(gid, sel.value);
}

function blank() {
  writeForm({ side: "Light", slip_type: "Character", title: "•New Character", caption: "", destiny: "1",
    lore: "", game_text: "", stats: STAT_DEFAULTS.Character, deploy: "3", forfeit: "3", icons: ["warrior"], affiliation: "Rebel",
    expansion: null, card_type: "", art: { kind: "none" } }, null);
  lastData = null; $("#versionRow").hidden = true; history.replaceState(null, "", "#"); resetHistory(); preview();
}

let qTimer = null;
$("#q").addEventListener("input", e => {
  clearTimeout(qTimer);
  const q = e.target.value.trim();
  if (q.length < 2) { $("#results").hidden = true; return; }
  qTimer = setTimeout(async () => {
    const list = await j(API + "search?q=" + encodeURIComponent(q) + "&limit=40");
    const ul = $("#results"); ul.innerHTML = "";
    for (const c of list) {
      const li = document.createElement("li"); li.tabIndex = 0;
      li.innerHTML = `<span><span class="side-${c.side}">●</span> ${esc(c.title)}</span><span class="meta">${esc(c.type)} · ${esc(c.set)}</span>`;
      li.onclick = () => loadCard(c.gempId); li.onkeydown = ev => { if (ev.key === "Enter") loadCard(c.gempId); };
      ul.appendChild(li);
    }
    ul.hidden = !list.length;
  }, 250);
});

form.addEventListener("input", e => {
  // a remaster's recorded slip line breaks only hold for the text as transcribed: editing the text drops them
  const LINES = { game_text: "game_text_lines", dark_text: "dark_text_lines", game_text_back: "game_text_back_lines" };
  if (LINES[e.target.name]) delete spec[LINES[e.target.name]];
  if (e.target.type !== "file") changed();
});
form.addEventListener("change", e => {
  if (e.target.name === "slip_type") {
    const st = e.target.value;
    spec = readForm();
    if (STAT_DEFAULTS[st] && !(spec.stats || []).length) statsUI(STAT_DEFAULTS[st]);
    if (st === "Site" || st === "System") $("#icons").querySelectorAll("input:checked").forEach(i => i.checked = false);   // pilot/warrior… don't belong on a location
    if (!spec.card_type || spec.card_type === spec.card_type.toUpperCase()) form.elements.card_type.value = BANNER(st);
  }
  if (e.target.name === "decipher_print" && spec && spec.dc_printed) {   // rev 84: printed text <-> errata text
    writeForm(dcSwap(readForm(), e.target.checked), lastData);
  }
  if (e.target.name === "wide" && e.target.checked && !form.elements.expansion.value && /Interrupt|Effect/.test(form.elements.slip_type.value)) form.elements.expansion.value = "Reflections Gold";
  if (e.target.type !== "file") changed();
});
$("#addStat").onclick = () => { const s = readForm(); s.stats.push(["STAT", ""]); statsUI(s.stats); changed(); };
$("#newBtn").onclick = blank;

// browse: every card by set / side / type
function showList(list) {
  const ul = $("#results"); ul.innerHTML = "";
  for (const c of list) {
    const li = document.createElement("li"); li.tabIndex = 0;
    li.innerHTML = `<span><span class="side-${c.side}">●</span> ${esc(c.title)}</span><span class="meta">${esc(c.type)} · ${esc(c.set)}</span>`;
    li.onclick = () => loadCard(c.gempId); li.onkeydown = ev => { if (ev.key === "Enter") loadCard(c.gempId); };
    ul.appendChild(li);
  }
  ul.hidden = !list.length;
}
let setsLoaded = false;
$("#browseBtn").onclick = async () => {
  const box = $("#browse"); box.hidden = !box.hidden; $("#browseBtn").setAttribute("aria-expanded", String(!box.hidden));
  if (box.hidden) { $("#results").hidden = true; return; }
  if (!setsLoaded) {
    const d = await j(API + "sets"); setsLoaded = true;
    const sel = $("#bSet"); sel.innerHTML = '<option value="">All sets</option>';
    const groups = {};
    for (const s of d.sets) {
      if (!groups[s.group]) { groups[s.group] = document.createElement("optgroup"); groups[s.group].label = s.group; sel.appendChild(groups[s.group]); }
      const o = document.createElement("option"); o.value = s.id; o.textContent = `${s.name} (${s.count})`; groups[s.group].appendChild(o);
    }
    for (const e of d.expansions || []) { const o = document.createElement("option"); o.value = e.id; o.textContent = `${e.name} (${e.count})`; $("#bExp").appendChild(o); }
    for (const t of d.types) { const o = document.createElement("option"); o.textContent = t; $("#bType").appendChild(o); }
    sel.value = "1";   // start on Premiere, as before
  }
  runBrowse();
};
async function runBrowse() {
  const p = new URLSearchParams({ exp: $("#bExp").value, set: $("#bSet").value, side: $("#bSide").value, type: $("#bType").value });
  const list = await j(API + "browse?" + p);
  $("#bCount").textContent = `${list.length} card${list.length === 1 ? "" : "s"}`;
  showList(list);
}
for (const id of ["#bSet", "#bSide", "#bType"]) $(id).onchange = runBrowse;
$("#bExp").onchange = () => { if ($("#bExp").value) $("#bSet").value = ""; runBrowse(); };   // a symbol spans many sets

function readFile(input, cb) {
  const f = input.files[0]; if (!f) return;
  if (f.size > 15e6) { alert("Please use an image under 15 MB."); return; }
  const r = new FileReader(); r.onload = () => cb(r.result); r.readAsDataURL(f);
}
$("#artFile").onchange = e => readFile(e.target, d => { spec = readForm(); spec.art = { kind: "upload", data: d, zoom: 1, fx: 0.5, fy: 0.5 }; artUI(null); changed(); });
$("#symFile").onchange = e => readFile(e.target, d => { spec = readForm(); spec.set_symbol = d; changed(); });
$("#podFlagFile").onchange = e => readFile(e.target, d => { spec = readForm(); spec.podracer_flag_data = d; form.elements.podracer_flag.value = "own"; changed(); });
$("#dlHolo").onclick = () => download("holotable");
$("#dlMaster").onclick = () => download("master");
$("#exportJson").onclick = () => {
  const s = readForm(); const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(s, null, 1)], { type: "application/json" }));
  a.download = (s.title || "card").replace(/[•<>:"/\\|?*]+/g, "").trim().replace(/\s+/g, "_") + ".json"; a.click();
};
$("#importJson").onchange = e => readFile(e.target, d => {
  try { const s = JSON.parse(atob(d.split(",")[1])); lastData = null; writeForm(s, null); resetHistory(); preview(); } catch (err) { alert("Not a card JSON file: " + err.message); }
});
$("#helpLink").onclick = e => { e.preventDefault(); $("#help").showModal(); };
document.querySelectorAll('a[href="#help"]').forEach(a => a.onclick = e => { e.preventDefault(); $("#help").showModal(); });

(async function init() {
  opts = await j(API + "options");
  fillSelect(form.elements.side, opts.sides);
  fillSelect(form.elements.slip_type, opts.slip_types);
  { // set marks: Original Virtual Sets 1-17, modern Virtual Sets 0-27, Virtual Blocks 1-9
    const sel = $("#setMark"); sel.innerHTML = '<option value="">None</option>';
    const grp = (label, pre, a, b, name) => { const g = document.createElement("optgroup"); g.label = label;
      for (let i = a; i <= b; i++) { const o = document.createElement("option"); o.value = pre + i; o.textContent = name + " " + i; g.appendChild(o); }
      sel.appendChild(g); };
    grp("Original Virtual Sets (2002–2008)", "ovs:", 1, 17, "Original Virtual Set");
    grp("Virtual Blocks (2009–2014)", "vb:", 1, 9, "Virtual Block");
    grp("Virtual Sets (2014–)", "pc:", 0, 27, "Virtual Set");
    grp("Future Virtual Sets", "pc:", 28, 40, "Virtual Set");
    { const g = document.createElement("optgroup"); g.label = "Other PC marks";
      for (const [v, t] of [["ovs:DS", "Defensive Shields, December 2006"], ["pc:D", "Virtual Defensive Shields (gold D)"], ["pc:P", "Virtual Premium (gold P)"], ["vb:D", "Virtual Block Shields (diamond D)"]]) {
        const o = document.createElement("option"); o.value = v; o.textContent = t; g.appendChild(o); }
      sel.appendChild(g); }
  }
  fillSelect(form.elements.affiliation, [null, ...opts.affiliations]);
  fillSelect(form.elements.expansion, opts.expansions, v => v ?? "— none —");
  $("#tokens").innerHTML = Object.entries(opts.tokens).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td>${esc(v)}</td></tr>`).join("");
  const m = location.hash.match(/card=([\w:^-]+)/), mv = location.hash.match(/version=([^&]+)/);
  if (m) loadCard(m[1], mv ? decodeURIComponent(mv[1]) : ""); else loadCard("5_5");
})();


// ---------- layout: move / resize / hide / reset pieces (stored in spec.layout, applied on top of the template) ----------
let boxes = {}, sel = "";
const PIECE_NAMES = { art: "Picture", affiliation: "Affiliation disc", title: "Title(s)", destiny: "Destiny", lore: "Lore",
  stats: "Stats row", banner: "Banner / type", game_text: "Game text", deploy: "Deploy", forfeit: "Forfeit", scomp: "Scomp ring",
  icons: "Side icons", set_mark: "Set mark", expansion: "Expansion symbol", coins: "Credit coins", ring_icons: "Episode / theme discs",
  margin_icon: "Margin icon", location_text: "Location text", parsec: "Parsec", copyright: "Copyright line", credits: "Credits", caption: "Caption strip", number: "Card number", label0: "Errata mark / label", label1: "Label 2" };
const darkLoc = () => spec && spec.side === "Dark" && (spec.slip_type === "Site" || spec.slip_type === "System");
const L = n => (((spec && spec.layout) || {})[n] || {});
function setL(n, patch) {
  spec.layout = { ...(spec.layout || {}) };
  const v = { ...L(n), ...patch };
  for (const k of Object.keys(v)) if (v[k] === null || v[k] === undefined || (k === "dx" || k === "dy") && !v[k] || (k === "sx" || k === "sy") && v[k] === 1 || k === "hidden" && !v[k]) delete v[k];
  if (Object.keys(v).length) spec.layout[n] = v; else delete spec.layout[n];
  if (!Object.keys(spec.layout).length) delete spec.layout;
  layoutFields(); schedule();
}
function piecesUI() {
  const p = (boxes && boxes.pieces) || {}, s_ = $("#lPiece"), cur = s_.value;
  const names = Object.keys(p).concat(Object.keys(spec.layout || {}).filter(n => !(n in p)));
  s_.innerHTML = '<option value="">— click the preview —</option>' + [...new Set(names)].map(n => `<option value="${n}">${esc(pieceName(n))}${spec.layout && spec.layout[n] ? " •" : ""}</option>`).join("");
  s_.value = names.includes(cur) ? cur : sel; layoutFields();
}
function layoutFields() {
  const n = sel, v = L(n), on = !!n;
  for (const id of ["#lSx", "#lSy", "#lHide", "#lReset", "#lLock"]) $(id).disabled = !on;
  document.querySelectorAll(".nudges button").forEach(b => b.disabled = !on);
  $("#lSx").value = on ? Math.round((v.sx || 1) * 100) : ""; $("#lSy").value = on ? Math.round((v.sy || 1) * 100) : "";
  $("#lHide").checked = !!v.hidden;
  $("#lInfo").textContent = on ? `Moved ${Math.round(v.dx || 0)}, ${Math.round(v.dy || 0)} px (print size).` : "";
}
function scale() { const img = $("#card"); return img.naturalWidth ? img.clientWidth / img.naturalWidth : 1; }
function drawSel() {
  const b = sel && boxes && boxes.pieces && boxes.pieces[sel], box = $("#selbox");
  if (!b) { box.hidden = true; return; }
  const k = scale(); box.hidden = false;
  Object.assign(box.style, { left: b[0] * k + "px", top: b[1] * k + "px", width: b[2] * k + "px", height: b[3] * k + "px" });
  box.querySelector(".selname").textContent = pieceName(sel);
}
function select(n) { sel = n || ""; $("#lPiece").value = sel; layoutFields(); drawSel(); if (typeof xFields === "function") xFields(); }
const pieceName = n => PIECE_NAMES[n] || (n.startsWith("x:") ? ((((spec && spec.extras) || []).find(e => "x:" + e.id === n) || {}).kind === "image" ? "Your picture " : "Your text ") + n.slice(3) : n);
function pieceAt(x, y) {   // the smallest piece box under the point (preview px)
  let best = "", area = 1e12;
  for (const [n, b] of Object.entries((boxes && boxes.pieces) || {})) {
    if (x >= b[0] && x <= b[0] + b[2] && y >= b[1] && y <= b[1] + b[3] && b[2] * b[3] < area) { best = n; area = b[2] * b[3]; }
  }
  return best;
}
$("#lPiece").onchange = e => select(e.target.value);
$("#lHide").onchange = e => setL(sel, { hidden: e.target.checked });
$("#lReset").onclick = () => { if (sel) { spec.layout = { ...(spec.layout || {}) }; delete spec.layout[sel]; setL(sel, {}); } };
$("#lResetAll").onclick = () => { delete spec.layout; layoutFields(); piecesUI(); schedule(); };
for (const [id, k] of [["#lSx", "sx"], ["#lSy", "sy"]]) $(id).onchange = e => {
  const v = Math.max(20, Math.min(400, +e.target.value || 100)) / 100, patch = { [k]: v };
  if ($("#lLock").checked) patch[k === "sx" ? "sy" : "sx"] = v; setL(sel, patch);
};
const nudge = (dx, dy, big) => { if (!sel) return; const st = big ? 20 : 4, f = darkLoc() ? -1 : 1, v = L(sel);
  setL(sel, { dx: (v.dx || 0) + dx * st * f, dy: (v.dy || 0) + dy * st * f }); };
document.querySelectorAll(".nudges button").forEach(b => b.onclick = e => { const [x, y] = b.dataset.n.split(",").map(Number); nudge(x, y, e.shiftKey); });
$("#cardwrap").addEventListener("keydown", e => {
  const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (m && sel) { e.preventDefault(); nudge(m[0], m[1], e.shiftKey); }
  if (e.key === "Escape") select("");
});
{ // drag on the preview: move the piece, or resize it from the corner handle
  let drag = null;
  const wrap = $("#cardwrap");
  wrap.addEventListener("pointerdown", e => {
    const r = wrap.getBoundingClientRect(), k = scale(), x = (e.clientX - r.left) / k, y = (e.clientY - r.top) / k;
    const resize = e.target.classList.contains("handle");
    if (!resize) { const n = pieceAt(x, y); select(n); if (!n) return; }
    const b = boxes.pieces[sel]; if (!b) return;
    wrap.focus(); wrap.setPointerCapture(e.pointerId);
    drag = { resize, x0: e.clientX, y0: e.clientY, b: [...b], v: { ...L(sel) } };
    if (!resize) {   // ghost: the piece's pixels, lifted off the current preview
      const img = $("#card"), g = $("#ghost"), k = scale();
      g.width = Math.max(1, Math.round(b[2])); g.height = Math.max(1, Math.round(b[3]));
      try { g.getContext("2d").drawImage(img, b[0], b[1], b[2], b[3], 0, 0, g.width, g.height); } catch (_) {}
      Object.assign(g.style, { left: b[0] * k + "px", top: b[1] * k + "px", width: b[2] * k + "px", height: b[3] * k + "px" }); g.hidden = false;
      Object.assign($("#dragfrom").style, { left: b[0] * k + "px", top: b[1] * k + "px", width: b[2] * k + "px", height: b[3] * k + "px" }); $("#dragfrom").hidden = false;
    }
    e.preventDefault();
  });
  wrap.addEventListener("pointermove", e => {
    if (!drag) return; const k = scale(), ddx = (e.clientX - drag.x0) / k, ddy = (e.clientY - drag.y0) / k, box = $("#selbox"), b = drag.b;
    if (drag.resize) {
      let w = Math.max(10, b[2] + ddx), h = Math.max(10, b[3] + ddy);
      if ($("#lLock").checked) { const f = Math.max(w / b[2], h / b[3]); w = b[2] * f; h = b[3] * f; }
      Object.assign(box.style, { width: w * k + "px", height: h * k + "px" }); drag.w = w; drag.h = h;
    } else {
      Object.assign(box.style, { left: (b[0] + ddx) * k + "px", top: (b[1] + ddy) * k + "px" }); drag.dx = ddx; drag.dy = ddy;
      Object.assign($("#ghost").style, { left: (b[0] + ddx) * k + "px", top: (b[1] + ddy) * k + "px" });
    }
  });
  const end = () => {
    if (!drag) return; const d = drag; drag = null; const f = darkLoc() ? -1 : 1;
    if (d.resize || !(Math.abs(d.dx || 0) > 0.5 || Math.abs(d.dy || 0) > 0.5)) { $("#ghost").hidden = true; $("#dragfrom").hidden = true; }   // a real move: the ghost stays put until the new render lands
    if (d.resize && d.w) setL(sel, { sx: +((d.v.sx || 1) * d.w / d.b[2]).toFixed(3), sy: +((d.v.sy || 1) * d.h / d.b[3]).toFixed(3) });
    else if (!d.resize && (Math.abs(d.dx || 0) > 0.5 || Math.abs(d.dy || 0) > 0.5))
      setL(sel, { dx: Math.round((d.v.dx || 0) + d.dx * 2 * f), dy: Math.round((d.v.dy || 0) + d.dy * 2 * f) });   // preview px -> print px (x2)
  };
  wrap.addEventListener("pointerup", end); wrap.addEventListener("pointercancel", end);
  window.addEventListener("resize", drawSel);
}
layoutFields();

// ---------- your own layers: text boxes and pictures (spec.extras), each a piece "x:<id>" ----------
const X = id => ((spec && spec.extras) || []).find(e => "x:" + e.id === id);
function newId() { let n = 1; const ids = new Set(((spec && spec.extras) || []).map(e => e.id)); while (ids.has("e" + n)) n++; return "e" + n; }
function addExtra(e) {
  spec = readForm(); spec.extras = [...(spec.extras || []), e];
  boxes = boxes || {}; boxes.pieces = { ...(boxes.pieces || {}) };
  sel = "x:" + e.id; schedule(); xFields();   // selected now; its box appears with the next render
}
function setX(patch) {
  const e = X(sel); if (!e) return;
  spec.extras = spec.extras.map(x => x === e ? { ...x, ...patch } : x); schedule();
}
function xFields() {
  const e = X(sel); $("#xEdit").hidden = !e; if (!e) return;
  const img = e.kind === "image";
  document.querySelectorAll(".xtext").forEach(n => n.hidden = img); document.querySelectorAll(".ximg").forEach(n => n.hidden = !img);
  $("#xText").value = e.text || ""; $("#xFont").value = e.font || "text"; $("#xSize").value = e.size || 56; $("#xAlign").value = e.align || "left";
  $("#xColor").value = e.color || "#ffffff"; $("#xBgOn").checked = !!e.bg; $("#xBg").value = e.bg || "#000000"; $("#xFit").value = e.fit || "contain";
}
$("#xAddText").onclick = () => {
  const land = spec && spec.wide;
  addExtra({ id: newId(), kind: "text", text: "Your text", x: land ? 700 : 400, y: land ? 600 : 900, w: 820, h: 160, size: 72, font: "bold", align: "center", color: "#ffffff", bg: "#000000" });
};
$("#xAddImg").onchange = e => readFile(e.target, d => {
  const im = new Image(); im.onload = () => { const w = 500, h = Math.round(500 * im.height / im.width);
    addExtra({ id: newId(), kind: "image", data: d, x: 566, y: 800, w, h, fit: "contain" }); e.target.value = ""; }; im.src = d;
});
$("#xText").oninput = e => setX({ text: e.target.value });
$("#xFont").onchange = e => setX({ font: e.target.value });
$("#xSize").onchange = e => setX({ size: Math.max(12, Math.min(400, +e.target.value || 56)) });
$("#xAlign").onchange = e => setX({ align: e.target.value });
$("#xColor").oninput = e => setX({ color: e.target.value });
$("#xBgOn").onchange = e => setX({ bg: e.target.checked ? $("#xBg").value : "" });
$("#xBg").oninput = e => { if ($("#xBgOn").checked) setX({ bg: e.target.value }); };
$("#xFit").onchange = e => setX({ fit: e.target.value });
$("#xDel").onclick = () => {
  const e = X(sel); if (!e) return; const n = sel;
  spec.extras = spec.extras.filter(x => x !== e); if (!spec.extras.length) delete spec.extras;
  if (spec.layout) { delete spec.layout[n]; if (!Object.keys(spec.layout).length) delete spec.layout; }
  select(""); schedule();
};


// ---------- undo / redo (whole card: fields and layout) ----------
let lastData = null, past = [], future = [], lastRec = 0, restoring = false;
const snap = () => JSON.stringify(spec);
function resetHistory() { past = [snap()]; future = []; histUI(); }
function record() {   // called on every change; typing within ~0.8 s counts as one step
  if (restoring || !spec) return;
  const now = Date.now(), cur = snap();
  if (past.length && past[past.length - 1] === cur) return;
  if (now - lastRec < 800 && past.length > 1) past[past.length - 1] = cur; else past.push(cur);
  if (past.length > 200) past.shift();
  lastRec = now; future = []; histUI();
}
function restore(js) {
  restoring = true; const keepSel = sel;
  writeForm(JSON.parse(js), lastData); layoutFor(spec); piecesUI(); select(keepSel);
  restoring = false; dirty = true; status(); clearTimeout(timer); if (auto) timer = setTimeout(preview, 150);
}
function undo() { if (past.length < 2) return; future.push(past.pop()); lastRec = 0; restore(past[past.length - 1]); histUI(); }
function redo() { if (!future.length) return; const js = future.pop(); past.push(js); lastRec = 0; restore(js); histUI(); }
function histUI() { $("#undoBtn").disabled = past.length < 2; $("#redoBtn").disabled = !future.length; }
$("#undoBtn").onclick = undo; $("#redoBtn").onclick = redo;
$("#updateBtn").onclick = () => preview();
document.addEventListener("keydown", e => {
  const mod = e.ctrlKey || e.metaKey, typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && document.activeElement.type !== "checkbox";
  if (mod && e.key === "Enter") { e.preventDefault(); preview(); return; }
  if (!mod || typing) return;   // inside a text field the browser's own undo applies
  if (e.key.toLowerCase() === "z" && !e.shiftKey) { e.preventDefault(); undo(); }
  else if (e.key.toLowerCase() === "y" || (e.key.toLowerCase() === "z" && e.shiftKey)) { e.preventDefault(); redo(); }
});
status(); histUI();
