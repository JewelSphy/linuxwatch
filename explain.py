import os
import re
import json
import math
import time
import logging
import urllib.request
from collections import Counter
from fastapi import APIRouter, HTTPException
from config import SERVER_DB_PATH, LLM_URL, LLM_MODEL, LLM_TIMEOUT, BASE_DIR
from db import connect
from fleet_alerts import METRICS, fleet_alert, utc_text

log = logging.getLogger("linuxwatch")

router = APIRouter()

RUNBOOK_DIR = os.path.join(BASE_DIR, "runbooks")
LOOKBACK = 30 * 60
# a match in the runbook title counts more than one in the body
TITLE_WEIGHT = 5
# only these metrics have a column in host_metrics (also keeps the SQL safe)
COLUMNS = ("cpu", "ram", "disk", "swap", "load_1")

SYSTEM_PROMPT = (
   "You explain server alerts to a student who runs a small Linux server. "
   "Use ONLY the facts and runbook steps given below. Do not invent numbers, processes or causes. "
   "If the runbook does not cover something, say so. "
   "If the value is only slightly over the limit or the facts show no clear cause, say the cause is unclear instead of guessing. "
   "Write at most 120 words: what happened, the most likely cause from the facts, then the steps to try "
   "and name the runbook file each step came from."
)


def words(text):
   return re.findall(r"[a-z0-9_]+", text.lower())


def load_chunks():
   """Split every runbook into chunks, one per '## ' heading."""
   chunks = []
   if not os.path.isdir(RUNBOOK_DIR):
      return chunks
   for name in sorted(os.listdir(RUNBOOK_DIR)):
      if not name.endswith(".md"):
         continue
      with open(os.path.join(RUNBOOK_DIR, name), encoding="utf-8") as f:
         text = f.read()
      title = text.splitlines()[0].lstrip("# ").strip() if text else name
      for part in re.split(r"^## ", text, flags=re.M)[1:]:
         heading, _, body = part.partition("\n")
         chunks.append({"source": name, "title": title, "heading": heading.strip(),
                        "text": body.strip(), "words": Counter(words((title + " ") * TITLE_WEIGHT + heading + " " + body))})
   return chunks


def score(query, chunk, doc_freq, total):
   """Words that show up in few chunks count more (simple TF-IDF)."""
   return sum(chunk["words"][w] * math.log(1 + total / doc_freq[w]) for w in set(query) if doc_freq.get(w))


def find_steps(query_text, chunks):
   """Score every chunk, then return the steps of the runbook file that scores highest, in file order."""
   query = words(query_text)
   doc_freq = Counter(w for c in chunks for w in c["words"])
   totals = Counter()
   for c in chunks:
      totals[c["source"]] += score(query, c, doc_freq, len(chunks))
   if not totals or totals.most_common(1)[0][1] == 0:
      return []
   best = totals.most_common(1)[0][0]
   return [c for c in chunks if c["source"] == best]


def recent_values(conn, alert):
   """Readings for the alert's metric from 30 minutes before it fired until it resolved (or now)."""
   if alert["metric"] not in COLUMNS:
      return []
   end = alert["resolved_at"] or time.time()
   rows = conn.execute(
      f"SELECT {alert['metric']} FROM host_metrics WHERE host = ? AND ts BETWEEN ? AND ? ORDER BY ts",
      (alert["host"], alert["fired_at"] - LOOKBACK, end)).fetchall()
   return [r[0] for r in rows]


def host_snapshot(conn, host):
   """Top processes and stopped services from the host's latest details."""
   row = conn.execute("SELECT data FROM host_details WHERE host = ?", (host,)).fetchone()
   if row is None:
      return [], []
   data = json.loads(row["data"])
   top = data.get("processes", [])[:5]
   down = [s["name"] for s in data.get("services", []) if not s["running"]]
   return top, down


def build_facts(alert, values, top, down):
   label, unit = METRICS.get(alert["metric"], (alert["metric"], ""))
   lines = [
      f"Host: {alert['host']}",
      f"Alert: {alert['level']} {label}, value {alert['value']}{unit}, limit {alert['threshold']}{unit}",
      f"Fired at: {utc_text(alert['fired_at'])} UTC",
      "Status: " + (f"resolved at {utc_text(alert['resolved_at'])} UTC" if alert["resolved_at"] else "still open"),
   ]
   if values:
      lines.append(f"{label} readings around the alert: first {values[0]}, lowest {min(values)}, "
                   f"highest {max(values)}, latest {values[-1]} ({len(values)} readings)")
   if top:
      lines.append("Top processes now: " + ", ".join(f"{p['name']} (cpu {p['cpu']}%, mem {p['mem']}%)" for p in top))
   if down:
      lines.append("Services not running: " + ", ".join(down))
   return "\n".join(lines)


def build_prompt(facts, steps):
   runbook = "\n\n".join(f"[{s['source']}] {s['heading']}\n{s['text']}" for s in steps) or "(no matching runbook steps)"
   return f"FACTS\n{facts}\n\nRUNBOOK\n{runbook}"


def ask_llm(prompt):
   """Call a local Ollama server. Returns the answer text, or None if the model can't be reached."""
   body = json.dumps({
      "model": LLM_MODEL,
      "stream": False,
      "options": {"temperature": 0.2},
      "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
   }).encode()
   req = urllib.request.Request(LLM_URL + "/api/chat", data=body, headers={"Content-Type": "application/json"})
   try:
      with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as resp:
         return json.loads(resp.read())["message"]["content"].strip()
   except Exception as e:
      log.error(f"LLM call failed: {e}")
      return None


@router.get("/alerts/{alert_id}/explain")
def explain_alert(alert_id: str):
   with connect(SERVER_DB_PATH) as conn:
      alert = fleet_alert(conn, alert_id)
      values = recent_values(conn, alert)
      top, down = host_snapshot(conn, alert["host"])

   label = METRICS.get(alert["metric"], (alert["metric"], ""))[0]
   query = f"{label} {alert['metric']} " + " ".join(p["name"] for p in top)
   steps = find_steps(query, load_chunks())
   answer = ask_llm(build_prompt(build_facts(alert, values, top, down), steps))
   return {
      "alert_id": alert_id,
      "explanation": answer,
      "llm_available": answer is not None,
      "runbook_steps": [{"source": s["source"], "heading": s["heading"], "text": s["text"]} for s in steps],
   }
