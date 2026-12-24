// Publie firestore.rules avec le SDK Admin (compte de service Firebase, sans l'outil firebase-tools).
import { readFileSync } from "node:fs";
import { initializeApp, cert } from "firebase-admin/app";
import { getSecurityRules } from "firebase-admin/security-rules";

const sa = JSON.parse(readFileSync(process.env.GOOGLE_APPLICATION_CREDENTIALS, "utf8"));
initializeApp({ credential: cert(sa), projectId: sa.project_id });
const src = readFileSync(new URL("../firestore.rules", import.meta.url), "utf8");
const rs = await getSecurityRules().releaseFirestoreRulesetFromSource(src);
console.log("Règles Firestore publiées :", rs.name, rs.createTime);
