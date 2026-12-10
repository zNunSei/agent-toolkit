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

def get_stats(since_days=7):
    """Get usage statistics for the last N days"""
    if not DB_PATH.exists():
        return {"message": "No data yet"}
    
    import datetime as dt
    cutoff = (dt.datetime.now() - dt.timedelta(days=since_days)).isoformat()
    
    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("SELECT COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(estimated_cost_usd) FROM usage WHERE timestamp >= ?", (cutoff,))
        row = cur.fetchone()
        
        cur.execute("SELECT skill, COUNT(*) as count, SUM(input_tokens + output_tokens) as total_tokens FROM usage WHERE timestamp >= ? GROUP BY skill ORDER BY total_tokens DESC LIMIT 10", (cutoff,))
        top_skills = [{"skill": r[0], "count": r[1], "tokens": r[2]} for r in cur.fetchall()]
        
        return {
            "period_days": since_days,
            "requests": row[0] or 0,
            "input_tokens": row[1] or 0,
            "output_tokens": row[2] or 0,
            "total_tokens": (row[1] or 0) + (row[2] or 0),
            "estimated_cost_usd": row[3] or 0.0,
            "top_skills": top_skills
        }

if __name__ == "__main__":
    import json
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--stats":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        print(json.dumps(get_stats(days), indent=2))