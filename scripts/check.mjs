#!/usr/bin/env node
// Vérifications du Carnet Biberons, utilisées par les hooks Claude Code et la skill /publier.
//   node scripts/check.mjs          -> syntaxe JS + cohérence des versions
//   node scripts/check.mjs hook     -> idem, appelé après une modification (lit le JSON du hook sur stdin)
//   node scripts/check.mjs prepush  -> avant « git push » : bloque si la page a changé sans nouvelle version de cache
// Code de sortie 2 = problème (Claude Code bloque et affiche le message).
import fs from "fs";
import path from "path";
import { execSync } from "child_process";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (f) => fs.readFileSync(path.join(ROOT, f), "utf8");
const mode = process.argv[2] || "all";
const errors = [];

function stdinJSON() { try { return JSON.parse(fs.readFileSync(0, "utf8") || "{}"); } catch { return {}; } }

function versions() {
  const html = read("index.html"), sw = read("sw.js");
  const page = (html.match(/v(\d+)\.(\d+)[^<]*Developed by J\.P/) || []);
  const cache = (sw.match(/carnet-biberons-v(\d+)/) || [])[1];
  return { page: page[1] ? page[1] + "." + page[2] : null, pageCompact: page[1] ? page[1] + page[2] : null, cache };
}

function checkSyntax() {
  const html = read("index.html");
  const scripts = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)];
  scripts.forEach((m, i) => {
    try { new Function(m[1]); }
    catch (e) {
      try { const AF = Object.getPrototypeOf(async function () {}).constructor; new AF(m[1]); }
      catch (e2) { errors.push(`index.html, script n°${i + 1} : ${e2.message}`); }
    }
  });
  for (const f of ["sw.js", "widget-scriptable.js"]) {
    if (!fs.existsSync(path.join(ROOT, f))) continue;
    try { const AF = Object.getPrototypeOf(async function () {}).constructor; new AF(read(f)); }
    catch (e) { errors.push(`${f} : ${e.message}`); }
  }
  const v = versions();
  if (!v.page) errors.push("Signature introuvable : le pied de page doit contenir « vX.Y — Developed by J.P ».");
  else if (v.pageCompact !== v.cache) errors.push(`Versions différentes : pied de page v${v.page} mais cache sw.js v${v.cache} (attendu carnet-biberons-v${v.pageCompact}).`);
}

function checkPrepush() {
  const input = stdinJSON();
  const cmd = (input.tool_input && input.tool_input.command) || "";
  if (input.tool_input && !/\bgit\b[^\n]*\bpush\b/.test(cmd)) process.exit(0);
  checkSyntax();
  try {
    execSync("git fetch -q origin main", { cwd: ROOT, stdio: "ignore" });
    const changed = execSync("git diff --name-only origin/main HEAD -- index.html", { cwd: ROOT }).toString().trim();
    if (changed) {
      const oldSw = execSync("git show origin/main:sw.js", { cwd: ROOT }).toString();
      const oldCache = (oldSw.match(/carnet-biberons-v(\d+)/) || [])[1];
      if (oldCache && oldCache === versions().cache) errors.push(`index.html a changé mais la version du cache est toujours v${oldCache} : les téléphones ne verront pas la mise à jour. Augmente la version (pied de page et sw.js).`);
    }
  } catch { /* pas de dépôt distant joignable : on ne bloque pas */ }
}

if (mode === "hook") {
  const input = stdinJSON();
  const f = (input.tool_input && (input.tool_input.file_path || input.tool_input.path)) || "";
  if (f && !/(index\.html|sw\.js|widget-scriptable\.js)$/.test(f)) process.exit(0);
  checkSyntax();
} else if (mode === "prepush") checkPrepush();
else checkSyntax();

if (errors.length) { console.error("Vérification du carnet :\n- " + errors.join("\n- ")); process.exit(2); }
if (mode === "all") console.log("OK : syntaxe et versions (v" + versions().page + ")");
