#!/usr/bin/env python3
"""Testes de loop em 3 estagios e arvore de contexto para Time IA."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Agentes\agent-toolkit")
SCRIPTS_DIR = TOOLKIT / "llm-router" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import team_orchestrator as orch  # noqa: E402


class TeamLoopAndContextTests(unittest.TestCase):
    def setUp(self):
        self.base_cfg = orch.load_config()
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.cfg = copy.deepcopy(self.base_cfg)
        self.cfg["db_path"] = str(self.tmp_path / "team_state.db")
        self.cfg["notifications_log"] = str(self.tmp_path / "notifications.log")

    def tearDown(self):
        self.tmp.cleanup()

    def test_three_stage_loop_rejects_and_spawns_fresh_implementor(self):
        import agent_loop  # noqa: E402

        con = orch.init_db(Path(self.cfg["db_path"]))
        try:
            probe = lambda cfg, name: (name in ("ollama", "freellmapi"), "online")
            seen_roles: list[str] = []

            def fake_invoke(cfg, connector, sys_p, user_p, confidential, level):
                if "Implementador" in sys_p:
                    seen_roles.append("implementador")
                    if "Reprovacao do Critico" not in user_p:
                        return ("def soma(a, b): return a - b  # bug", 120, 40, "qwen2.5-coder:7b")
                    return ("def soma(a, b): return a + b", 140, 45, "qwen2.5-coder:7b")
                if "Revisor" in sys_p:
                    seen_roles.append("revisor")
                    if "a - b" in user_p:
                        return ("[FLAG]\nOperador incorreto na soma.", 90, 30, "smart")
                    return ("[PASS]\nImplementacao cirurgica validada.", 85, 25, "smart")
                if "Critico" in sys_p:
                    seen_roles.append("critico")
                    if "a - b" in user_p or "[FLAG]" in user_p:
                        return (json.dumps({"verdict": "REJECT", "root_cause": "Subtracao no lugar de soma", "required_fix": "Usar a + b"}), 100, 35, "smart")
                    return (json.dumps({"verdict": "APPROVE", "root_cause": "", "required_fix": ""}), 95, 20, "smart")
                raise AssertionError(f"Prompt inesperado: {sys_p}")

            res = agent_loop.run_three_stage_loop(
                self.cfg, con, "Implementar funcao soma(a, b)",
                max_cycles=4, max_agent_tokens=250000, use_rag=False,
                invoke_fn=fake_invoke, probe_fn=probe,
            )
            self.assertEqual(res["status"], "completed")
            self.assertEqual(res["cycles_used"], 2)
            self.assertEqual(seen_roles, ["implementador", "revisor", "critico", "implementador", "revisor", "critico"])
            rows = con.execute("SELECT agent_role, cycle_num, genius_zone FROM agent_contexts WHERE task_id = ? ORDER BY cycle_num, created_at", (res["task_id"],)).fetchall()
            self.assertGreaterEqual(len(rows), 7)
            self.assertTrue(all(r["genius_zone"] == "optimal" for r in rows))
        finally:
            con.close()

    def test_loop_routes_critic_to_gemini_app_when_available(self):
        import agent_loop  # noqa: E402

        con = orch.init_db(Path(self.cfg["db_path"]))
        try:
            probe = lambda cfg, name: (name in ("freellmapi", "ollama", "gemini_app"), "online")
            connectors_by_role: list[tuple[str, str]] = []

            def fake_invoke(cfg, connector, sys_p, user_p, confidential, level):
                if "Implementador" in sys_p:
                    connectors_by_role.append(("implementador", connector))
                    return ("def ok(): return 1", 50, 20, "smart")
                if "Revisor" in sys_p:
                    connectors_by_role.append(("revisor", connector))
                    return ("[PASS]\nOK", 40, 10, "qwen2.5-coder:7b")
                if "Critico" in sys_p:
                    connectors_by_role.append(("critico", connector))
                    return (json.dumps({"verdict": "APPROVE", "root_cause": "", "required_fix": ""}), 60, 15, "gemini-pro")
                raise AssertionError(sys_p)

            res = agent_loop.run_three_stage_loop(
                self.cfg, con, "Criar funcao ok", max_cycles=2, use_rag=False, invoke_fn=fake_invoke, probe_fn=probe
            )
            self.assertEqual(res["status"], "completed")
            self.assertEqual(res["critic"], "gemini_app")
            self.assertIn(("critico", "gemini_app"), connectors_by_role)
        finally:
            con.close()

    def test_loop_diff_cache_stops_duplicate_output(self):
        import agent_loop  # noqa: E402

        con = orch.init_db(Path(self.cfg["db_path"]))
        try:
            probe = lambda cfg, name: (name in ("freellmapi", "ollama"), "online")
            rev_calls = 0

            def fake_invoke(cfg, connector, sys_p, user_p, confidential, level):
                nonlocal rev_calls
                if "Implementador" in sys_p:
                    return ("def x(): return 42", 20, 10, "smart")
                if "Revisor" in sys_p:
                    rev_calls += 1
                    return ("[FLAG]\nPrecisa ajuste", 20, 10, "smart")
                return (json.dumps({"verdict": "REJECT", "root_cause": "R", "required_fix": "F"}), 20, 10, "smart")

            res = agent_loop.run_three_stage_loop(
                self.cfg, con, "Criar x", max_cycles=4, use_rag=False, invoke_fn=fake_invoke, probe_fn=probe
            )
            self.assertEqual(res["status"], "escalated")
            self.assertIn("diff cache hit", res["escalation_reason"])
            self.assertEqual(rev_calls, 1)
        finally:
            con.close()

    def test_loop_fast_rejects_python_syntax_error_without_llm_review(self):
        import agent_loop  # noqa: E402

        con = orch.init_db(Path(self.cfg["db_path"]))
        try:
            probe = lambda cfg, name: (name in ("freellmapi", "ollama"), "online")
            rev_or_crit_calls = 0

            def fake_invoke(cfg, connector, sys_p, user_p, confidential, level):
                nonlocal rev_or_crit_calls
                if "Implementador" in sys_p:
                    if "SyntaxError" not in user_p:
                        return ("```python\ndef quebrado(:\n    pass\n```", 20, 10, "smart")
                    return ("```python\ndef ok():\n    return 1\n```", 20, 10, "smart")
                rev_or_crit_calls += 1
                if "Revisor" in sys_p:
                    return ("[PASS]\nOK", 15, 5, "smart")
                return (json.dumps({"verdict": "APPROVE", "root_cause": "", "required_fix": ""}), 15, 5, "smart")

            res = agent_loop.run_three_stage_loop(
                self.cfg, con, "Criar funcao ok", max_cycles=3, use_rag=False, invoke_fn=fake_invoke, probe_fn=probe
            )
            self.assertEqual(res["status"], "completed")
            self.assertEqual(res["cycles_used"], 2)
            self.assertEqual(rev_or_crit_calls, 2)
        finally:
            con.close()

    def test_context_tree_tracks_orchestrator_workflows_and_descendants(self):
        sys.path.insert(0, str(TOOLKIT / "plugins" / "quota-watch" / "scripts"))
        import agent_loop  # noqa: E402
        import context_tree  # noqa: E402

        db_path = Path(self.cfg["db_path"])
        con = orch.init_db(db_path)
        try:
            agent_loop._record_agent_context(con, "t1:orch", "t1", None, "orchestrator", 0, "antigravity", "orchestrator", 1000, 500, 250000, "running")
            agent_loop._record_agent_context(con, "t1:c1:imp", "t1", "t1:orch", "implementador", 1, "ollama", "qwen2.5-coder:7b", 4000, 1000, 250000, "completed")
            con.execute("INSERT INTO tasks (id, prompt, status, created_at, updated_at) VALUES ('t1', 'x', 'running', '2026-01-01', '2026-01-01')")
            con.commit()
        finally:
            con.close()

        brain = self.tmp_path / "brain"
        root_id = "11111111-1111-1111-1111-111111111111"
        sub_id = "22222222-2222-2222-2222-222222222222"
        leaf_id = "33333333-3333-3333-3333-333333333333"
        for cid, body in (
            (root_id, json.dumps({"type": "TOOL_CALL", "content": f'"run_workflow" "invoke_subagent" -> {sub_id}'})),
            (sub_id, json.dumps({"type": "TOOL_CALL", "content": f'"invoke_subagent" -> {leaf_id}'})),
            (leaf_id, json.dumps({"type": "GENERIC", "content": "leaf result"})),
        ):
            p = brain / cid / ".system_generated" / "logs" / "transcript.jsonl"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body + "\n", encoding="utf-8")

        snap = context_tree.build_context_snapshot(brain_dir=brain, db_path=db_path)
        self.assertGreaterEqual(snap["summary"]["total_agents"], 5)
        self.assertEqual(snap["summary"]["over_300k"], 0)
        self.assertEqual(len(snap["orchestrator_trees"]), 1)
        self.assertEqual(snap["orchestrator_trees"][0]["children"][0]["role"], "implementador")
        agy_root = snap["antigravity_trees"][0]
        self.assertTrue(any(c["role"] == "workflow" for c in agy_root["children"]))
        sub_nodes = [c for c in agy_root["children"] if c["role"] == "subagent"]
        self.assertEqual(len(sub_nodes), 1)
        self.assertEqual(sub_nodes[0]["children"][0]["id"], leaf_id)


if __name__ == "__main__":
    unittest.main()
