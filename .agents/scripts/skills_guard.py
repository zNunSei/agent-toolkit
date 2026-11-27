import sys
import json
import re

def main():
    try:
        raw = sys.stdin.read()
        if raw.strip():
            data = json.loads(raw)
            cmd = data.get("toolCall", {}).get("args", {}).get("CommandLine", "")
            if re.search(r"taskkill.*node.*3001|stop-freellmapi", cmd, re.I):
                json.dump({
                    "decision": "deny",
                    "reason": "Bloqueado por seguranca: Nao encerre o FreeLLMAPI sem solicitacao explicita."
                }, sys.stdout)
                return
    except Exception:
        pass

    json.dump({"decision": "allow"}, sys.stdout)

if __name__ == "__main__":
    main()
