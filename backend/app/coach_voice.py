"""The coach's voice: plain-language explanations, grounded in engine facts.

Uses a local Ollama model when one is installed (free, private, on your GPU). Without it, it falls
back to careful templates. Either way the chess content (moves, evaluations, motifs) comes from
Stockfish / the tablebase — the language model only phrases it, and is told never to add moves.
"""

from __future__ import annotations

import hashlib
import re
import threading
import logging
import sqlite3
import time

import httpx

from . import db

log = logging.getLogger("chess_trainer.coach_voice")

OLLAMA = "http://127.0.0.1:11434"
PREFERRED = ["qwen2.5:7b", "llama3.1:8b", "qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "qwen2.5:1.5b"]

SYSTEM = (
    "You are Dron, a warm, concise chess guru (named after Dronacharya) talking to your student. "
    "Use ONLY the facts provided (moves, evaluations, motifs). Never invent moves, variations or evaluations. "
    "Use standard algebraic notation exactly as given. No headings, no lists unless asked. "
    "Speak directly to the student ('you'). Keep it short."
)

_status_cache: dict = {"t": 0.0, "value": None}


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.execute("CREATE TABLE IF NOT EXISTS llm_cache (key TEXT PRIMARY KEY, text TEXT NOT NULL, model TEXT, created_at INTEGER)")


def status(refresh: bool = False) -> dict:
    """Is a local model available? Cached for 30 seconds."""
    if not refresh and time.time() - _status_cache["t"] < 30 and _status_cache["value"]:
        return _status_cache["value"]
    out = {"available": False, "model": None, "installed": False}
    try:
        r = httpx.get(f"{OLLAMA}/api/tags", timeout=2)
        r.raise_for_status()
        out["installed"] = True
        names = [m["name"] for m in r.json().get("models", [])]
        chosen = db.get_setting("ai_model")
        if chosen not in names:
            chosen = next((p for p in PREFERRED if p in names), names[0] if names else None)
        out.update(available=chosen is not None, model=chosen, models=names)
    except Exception:
        pass
    _status_cache.update(t=time.time(), value=out)
    return out


SAN_RE = re.compile(r"\b(?:O-O(?:-O)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8]|[a-h][1-8](?:=[QRBN])?)(?:=[QRBN])?[+#]?")


def _grounded(text: str, facts: str) -> bool:
    """Reject AI text that mentions a move that isn't in the engine facts (small models can invent moves)."""
    allowed = {m.rstrip("+#") for m in SAN_RE.findall(facts)}
    used = {m.rstrip("+#") for m in SAN_RE.findall(text)}
    return used <= allowed


def warm() -> None:
    """Load the model into GPU memory in the background so the first explanation is fast."""
    def run() -> None:
        st = status(refresh=True)
        if st["available"]:
            try:
                httpx.post(f"{OLLAMA}/api/generate", json={"model": st["model"], "prompt": "", "keep_alive": "60m"}, timeout=180)
            except Exception:
                pass
    threading.Thread(target=run, daemon=True).start()


def generate(prompt: str, fallback: str, cache_key: str | None = None, max_tokens: int = 180) -> dict:
    """Return {"text", "source": "ai"|"coach"}; falls back to the template on any problem."""
    st = status()
    if not st["available"]:
        return {"text": fallback, "source": "coach"}
    key = hashlib.sha1(f"{st['model']}|{cache_key or prompt}".encode()).hexdigest()
    with db.session() as c:
        _schema(c)
        row = c.execute("SELECT text FROM llm_cache WHERE key = ?", (key,)).fetchone()
    if row:
        return {"text": row["text"], "source": "ai"}
    try:
        r = httpx.post(
            f"{OLLAMA}/api/chat",
            json={
                "model": st["model"], "stream": False, "keep_alive": "60m",
                "options": {"temperature": 0.3, "num_predict": max_tokens},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            },
            timeout=90,
        )
        r.raise_for_status()
        text = r.json()["message"]["content"].strip()
    except Exception as exc:
        log.warning("local model failed: %s", exc)
        return {"text": fallback, "source": "coach"}
    if not text or not _grounded(text, prompt + " " + fallback):
        log.info("AI text rejected (ungrounded moves); using template")
        return {"text": fallback, "source": "coach"}
    with db.session() as c:
        _schema(c)
        c.execute("INSERT OR REPLACE INTO llm_cache VALUES (?, ?, ?, strftime('%s','now'))", (key, text, st["model"]))
    return {"text": text, "source": "ai"}


# ------------------------------------------------------------------ uses

TAG_PLAIN = {
    "missed_mate": "there was a forced checkmate",
    "allowed_mate": "it allowed a forced checkmate",
    "hanging_piece": "it left a piece undefended",
    "missed_fork": "you missed a fork",
    "missed_material": "you could have won material",
    "missed_check": "a strong check was available",
}


def explain_mistake(m: dict) -> dict:
    """m: a mistake_puzzles row (+ phase/tags)."""
    tags = (m.get("tags") or "").split() if isinstance(m.get("tags"), str) else [t["key"] for t in m.get("tags", [])]
    why = "; ".join(TAG_PLAIN[t] for t in tags if t in TAG_PLAIN)
    fallback = (
        f"{m['played_san']} cost you about {round(m['drop'])}% of your winning chances"
        + (f" — {why}." if why else ".")
        + f" {m['best_san']} was stronger; the main line is {m['line_san']}."
        + " Before every move, ask: what does my opponent threaten, and what can I attack?"
    )
    prompt = (
        f"Position phase: {m.get('phase')}. The student played {m['played_san']}, losing about {round(m['drop'])}% "
        f"winning chances. Engine best move: {m['best_san']}. Engine main line: {m['line_san']}. "
        f"Detected motif: {why or 'none detected'}.\n"
        "In 2-3 sentences: explain why the best move is better (using only these facts) and give one practical "
        "habit that would have helped find it."
    )
    return generate(prompt, fallback, cache_key=f"mistake:{m['id']}")


def game_summary(game: dict, report: dict) -> dict:
    you = report["user_color"]
    side = report[you]
    phases = ", ".join(f"{k} {v['accuracy']}%" for k, v in report.get("phases", {}).items())
    lessons = " ".join(report.get("lessons", []))
    fallback = lessons or "A clean game — keep it up."
    prompt = (
        f"Game result for the student: {game.get('user_result')}. Opening: {game.get('opening')}. "
        f"Student accuracy {side['accuracy']}% with {side['inaccuracy']} inaccuracies, {side['mistake']} mistakes, "
        f"{side['blunder']} blunders. Accuracy by phase: {phases}. Coach notes (facts): {lessons}\n"
        "Write 3 short sentences: what went well, the main lesson, and what to practice next."
    )
    return generate(prompt, fallback, cache_key=f"game:{game['id']}:{side['accuracy']}", max_tokens=200)


def daily_message(ctx: dict) -> dict:
    """ctx: name-free facts about today (modules, streak, insight, session length)."""
    mods = " and ".join(ctx.get("modules", [])) or "your next topics"
    insight = ctx.get("insight")
    streak = ctx.get("streak", 0)
    fallback = (
        (f"Day {streak + 1} of your streak. " if streak else "Welcome back. ")
        + f"Today we work on {mods}"
        + (f" — {insight[0].lower() + insight[1:].rstrip('.')}" if insight else "")
        + f". About {ctx.get('minutes', 30)} minutes; just press start and I'll guide you through it."
    )
    prompt = (
        f"Facts: current streak {streak} days; today's modules: {mods}; session length {ctx.get('minutes')} minutes; "
        f"stage: {ctx.get('stage')}; latest observation: {insight or 'none'}; puzzle rating {ctx.get('rating')}.\n"
        "Write a 2-sentence encouraging message for today's training that mentions the modules and why they matter."
    )
    return generate(prompt, fallback, cache_key=f"daily:{ctx.get('date')}:{mods}:{insight}", max_tokens=120)
