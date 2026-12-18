import sqlite3
import datetime
from pathlib import Path

DB_PATH = Path(r"C:\Agentes\monitoring\token-tracker\tokens.db")

def init_db():
    """Initialize the database if it doesn't exist"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS usage (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                skill TEXT,
                model TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                estimated_cost_usd REAL
            )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON usage(timestamp)")

def log_usage(skill, model, input_tokens, output_tokens, cost=0.0):
    if not DB_PATH.exists():
        init_db()
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            INSERT INTO usage (timestamp, skill, model, input_tokens, output_tokens, estimated_cost_usd)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (datetime.datetime.now().isoformat(), skill, model, input_tokens, output_tokens, cost))
        con.commit()

FREEAPI_DB_PATH = Path(r"C:\Agentes\tools\freellmapi\server\data\freeapi.db")
BRAIN_DIR = Path.home() / ".gemini" / "antigravity" / "brain"


def _scan_transcript_usage(since_days: int = 7) -> dict:
    """Scan Antigravity transcripts modified within since_days for real skill and MCP usage."""
    import re
    import time
    from collections import Counter

    if not BRAIN_DIR.exists():
        return {"conversations_scanned": 0, "top_skills": [], "top_mcps": []}

    cutoff_ts = time.time() - (since_days * 86400)
    skill_cnt: Counter[str] = Counter()
    mcp_cnt: Counter[str] = Counter()
    scanned = 0
    skill_re = re.compile(r"([A-Za-z0-9_-]+)[/\\]SKILL\.md")
    mcp_re = re.compile(r'"(?:tool_name|name)":\s*"(mcp_[A-Za-z0-9_-]+)"|"ServerName":\s*"([^"]+)"')

    for tr in BRAIN_DIR.glob("*/.system_generated/logs/transcript.jsonl"):
        try:
            if tr.stat().st_mtime < cutoff_ts:
                continue
            txt = tr.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        scanned += 1
        for m in skill_re.finditer(txt):
            skill_cnt[m.group(1)] += 1
        for m in mcp_re.finditer(txt):
            if m.group(1):
                srv = m.group(1).split("_", 2)[1] if "_" in m.group(1) else m.group(1)
                mcp_cnt[srv] += 1
            elif m.group(2):
                mcp_cnt[m.group(2)] += 1

    return {
        "conversations_scanned": scanned,
        "top_skills": [{"skill": k, "mentions": v} for k, v in skill_cnt.most_common(15)],
        "top_mcps": [{"server": k, "calls": v} for k, v in mcp_cnt.most_common(10)],
    }


def get_stats(since_days=7):
    """Get unified usage statistics for the last N days across tokens.db, freeapi.db, and transcripts."""
    import datetime as dt
    cutoff = (dt.datetime.now() - dt.timedelta(days=since_days)).isoformat()
    result = {
        "period_days": since_days,
        "requests": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "estimated_cost_usd": 0.0,
        "top_skills": [],
        "freellmapi_requests": 0,
        "freellmapi_tokens": 0,
        "freellmapi_top_models": [],
        "transcripts": {},
    }

    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as con:
            cur = con.cursor()
            cur.execute("SELECT COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(estimated_cost_usd) FROM usage WHERE timestamp >= ?", (cutoff,))
            row = cur.fetchone()
            cur.execute("SELECT skill, COUNT(*) as count, SUM(input_tokens + output_tokens) as total_tokens FROM usage WHERE timestamp >= ? GROUP BY skill ORDER BY total_tokens DESC LIMIT 10", (cutoff,))
            result["requests"] = row[0] or 0
            result["input_tokens"] = row[1] or 0
            result["output_tokens"] = row[2] or 0
            result["total_tokens"] = (row[1] or 0) + (row[2] or 0)
            result["estimated_cost_usd"] = row[3] or 0.0
            result["top_skills"] = [{"skill": r[0], "count": r[1], "tokens": r[2]} for r in cur.fetchall()]

    if FREEAPI_DB_PATH.exists():
        try:
            with sqlite3.connect(f"file:{FREEAPI_DB_PATH}?mode=ro", uri=True) as fcon:
                fcur = fcon.cursor()
                cutoff_sql = cutoff[:19].replace("T", " ")
                fcur.execute(
                    "SELECT COUNT(*), COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0) "
                    "FROM requests WHERE created_at >= ?",
                    (cutoff_sql,),
                )
                frow = fcur.fetchone()
                result["freellmapi_requests"] = frow[0] or 0
                result["freellmapi_tokens"] = (frow[1] or 0) + (frow[2] or 0)
                fcur.execute(
                    "SELECT COALESCE(platform, ''), COALESCE(model_id, ''), COUNT(*) as c, "
                    "COALESCE(SUM(COALESCE(input_tokens, 0) + COALESCE(output_tokens, 0)), 0) as tok "
                    "FROM requests WHERE created_at >= ? GROUP BY platform, model_id ORDER BY c DESC LIMIT 8",
                    (cutoff_sql,),
                )
                result["freellmapi_top_models"] = [
                    {"platform": r[0], "model": r[1], "requests": r[2], "tokens": r[3]}
                    for r in fcur.fetchall()
                ]
        except sqlite3.Error:
            pass

    result["transcripts"] = _scan_transcript_usage(since_days=since_days)
    return result

if __name__ == "__main__":
    import json
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--stats":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        print(json.dumps(get_stats(days), indent=2))