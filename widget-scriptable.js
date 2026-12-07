// Carnet Biberons — widget écran verrouillé (Scriptable)
// Developed by J.P — ne partage pas ce script : il contient votre code famille.
const CODE = "__CODE__";
const APP = "__APP__";
const BASE = "https://firestore.googleapis.com/v1/projects/carnet-biberons/databases/(default)/documents/families/" + CODE;

function val(f) {
  if (!f) return null;
  if ("integerValue" in f) return Number(f.integerValue);
  if ("doubleValue" in f) return Number(f.doubleValue);
  if ("stringValue" in f) return f.stringValue;
  return null;
}
async function last(col, field, n) {
  const r = new Request(BASE + ":runQuery");
  r.method = "POST";
  r.headers = { "Content-Type": "application/json" };
  r.body = JSON.stringify({ structuredQuery: { from: [{ collectionId: col }], orderBy: [{ field: { fieldPath: field }, direction: "DESCENDING" }], limit: n } });
  const res = await r.loadJSON();
  if (!Array.isArray(res)) throw new Error((res && res.error && res.error.message) || "Lecture impossible");
  return res.filter(x => x.document).map(x => {
    const o = {}, fl = x.document.fields || {};
    for (const k in fl) o[k] = val(fl[k]);
    return o;
  });
}
async function babyName() {
  try { const r = new Request(BASE + "/baby/profile"); const d = await r.loadJSON(); return (d.fields && val(d.fields.name)) || "Bébé"; } catch (e) { return "Bébé"; }
}
function hm(ts) { const d = new Date(ts); return d.getHours() + " h " + String(d.getMinutes()).padStart(2, "0"); }
function dur(ms) { const m = Math.max(0, Math.round(ms / 60000)); return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + String(m % 60).padStart(2, "0"); }
function median(a) { const s = a.slice().sort((x, y) => x - y), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; }

async function data() {
  const [feeds, sleeps, events, name] = await Promise.all([last("feeds", "ts", 10), last("sleeps", "start", 3), last("events", "ts", 20), babyName()]);
  const now = Date.now(), out = { name, now };
  if (feeds.length) {
    out.feed = feeds[0];
    const gaps = [];
    for (let i = 0; i + 1 < feeds.length; i++) { const g = feeds[i].ts - feeds[i + 1].ts; if (g > 45 * 60000 && g < 8 * 3600000) gaps.push(g); }
    out.nextFeed = feeds[0].ts + (gaps.length ? Math.min(6 * 3600000, Math.max(90 * 60000, median(gaps))) : 3 * 3600000);
  }
  const s = sleeps[0];
  if (s && (s.end === null || s.end === undefined)) out.asleep = s.start;
  else if (s && now - s.end < 12 * 3600000) out.awake = s.end;
  const doses = events.filter(e => e.kind === "dose");
  if (doses.length && now - doses[0].ts < 30 * 3600000) {
    const in24 = doses.filter(e => e.ts > now - 24 * 3600000);
    let next = doses[0].ts + 6 * 3600000;
    if (in24.length >= 4) next = Math.max(next, in24[3].ts + 24 * 3600000);
    out.dose = { last: doses[0].ts, next, n24: in24.length };
  }
  return out;
}

function line(w, txt, size, op) { const t = w.addText(txt); t.font = Font.semiboldSystemFont(size); t.textOpacity = op || 1; t.lineLimit = 1; t.minimumScaleFactor = 0.7; return t; }
function timerRow(w, label, since, size) {
  const st = w.addStack(); st.centerAlignContent();
  const a = st.addText(label + " "); a.font = Font.boldSystemFont(size); a.lineLimit = 1;
  const d = st.addDate(new Date(since)); d.applyTimerStyle(); d.font = Font.boldMonospacedSystemFont(size); d.lineLimit = 1;
  return st;
}

async function build() {
  const fam = config.widgetFamily || "medium", w = new ListWidget();
  w.url = APP;
  let D;
  try { D = await data(); } catch (e) {
    line(w, "Carnet Biberons", 13); line(w, "Pas de connexion", 11, 0.7);
    w.refreshAfterDate = new Date(Date.now() + 5 * 60000); return w;
  }
  const now = D.now, feedTxt = D.feed ? "🍼 " + hm(D.feed.ts) + " · " + D.feed.ml + " ml" : "🍼 aucun biberon";
  const nextTxt = D.nextFeed ? (D.nextFeed <= now ? "🍼 biberon à donner" : "🍼 prochain vers " + hm(D.nextFeed)) : "";
  const doseTxt = D.dose ? (now >= D.dose.next ? "💊 Doliprane possible" : "💊 pas avant " + hm(D.dose.next)) : "";

  if (fam === "accessoryCircular") {
    w.addSpacer();
    const t = w.addText(D.asleep ? "🌙" : "🍼"); t.centerAlignText(); t.font = Font.systemFont(14);
    const d = w.addDate(new Date(D.asleep || (D.feed ? D.feed.ts : now))); d.applyTimerStyle(); d.centerAlignText(); d.font = Font.boldMonospacedSystemFont(12); d.minimumScaleFactor = 0.6;
    w.addSpacer();
  } else if (fam === "accessoryInline") {
    w.addText(D.asleep ? "🌙 " + D.name + " dort depuis " + hm(D.asleep) : feedTxt);
  } else if (fam === "accessoryRectangular") {
    if (D.asleep) timerRow(w, "🌙 Dort", D.asleep, 14);
    else if (D.awake) timerRow(w, "☀️ Éveillé", D.awake, 14);
    else line(w, D.name, 14);
    line(w, feedTxt, 12, 0.85);
    line(w, D.dose && now < D.dose.next ? doseTxt : nextTxt, 12, 0.85);
  } else {
    w.backgroundGradient = (() => { const g = new LinearGradient(); g.colors = D.asleep ? [new Color("#3F4C99"), new Color("#1B2350")] : [new Color("#1F7A6C"), new Color("#134E46")]; g.locations = [0, 1]; return g; })();
    const head = w.addText(D.name.toUpperCase()); head.font = Font.boldSystemFont(11); head.textColor = Color.white(); head.textOpacity = 0.7;
    w.addSpacer(4);
    const big = D.asleep ? timerRow(w, "🌙", D.asleep, 22) : D.awake ? timerRow(w, "☀️", D.awake, 22) : null;
    if (big) big.addSpacer();
    const sub = w.addText(D.asleep ? "dort depuis " + hm(D.asleep) : D.awake ? "éveillé depuis " + hm(D.awake) : ""); sub.font = Font.systemFont(11); sub.textColor = Color.white(); sub.textOpacity = 0.75;
    w.addSpacer();
    [feedTxt, nextTxt, doseTxt].filter(Boolean).forEach(t => { const x = line(w, t, fam === "small" ? 11.5 : 13); x.textColor = Color.white(); });
  }
  w.refreshAfterDate = new Date(Date.now() + 10 * 60000);
  return w;
}

const widget = await build();
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();
Script.complete();
