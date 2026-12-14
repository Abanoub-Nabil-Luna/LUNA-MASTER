# -*- coding: utf-8 -*-
"""Catalog feature: فهرس المحادثات الموحد ورسم علاقاتها — Conversation Graph.

فهرس عام واحد لكل المحادثات وعلاقاتها: كل محادثة عقدة، وكل علاقة ضلع
مُنوّع النوع مع مصدره ودليله. العلاقات أنواعها: related_to وcontinues
وsame_topic وsame_project وreferences وforked_from وcorrects وsupersedes
وشares_artifact وshares_task. الاكتشاف التلقائي يقترح فقط؛ الربط اليدوي
والفك يبقيان قرار المستخدم. supersedes يعني أن الأحدث يحمل القرار الأخير:
الاستعلام عن "آخر قرار" يمشي على سلسلة supersedes حتى النهاية.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from loky_safety_net import sanitize_log_text


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_GRAPH_PATH = PROJECT_ROOT / "data" / "state" / "conversation_graph.json"

RELATION_TYPES = {
    "related_to", "continues", "same_topic", "same_project", "references",
    "forked_from", "corrects", "supersedes", "shares_artifact", "shares_task",
}
MAX_NODES = 500
MAX_EDGES_PER_PAIR = 5
MAX_TITLE_CHARS = 200
MAX_SUMMARY_CHARS = 800
MAX_NOTE_CHARS = 400


class ConversationGraphError(ValueError):
    """طلب فهرس المحادثات ينتهك عقد الرسم المحدود."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _conversation_id(value: Any) -> str:
    result = str(value or "").strip()
    if not re.fullmatch(r"[0-9a-zA-Z_-]{4,80}", result):
        raise ConversationGraphError("معرّف المحادثة غير صالح.")
    return result


class ConversationGraph:
    """فهرس محادثات بعلاقات مُنوّعة — تخزين محلي ذري بحجم مقيد."""

    def __init__(self, path: str | Path | None = None, max_nodes: int = MAX_NODES):
        self.path = Path(path or DEFAULT_GRAPH_PATH).expanduser()
        self.max_nodes = max(20, min(int(max_nodes), 5000))
        self._lock = threading.RLock()
        self._nodes: dict[str, dict[str, Any]] = {}
        self._edges: list[dict[str, Any]] = []
        self._load()

    # ---- persistence
    def _load(self) -> None:
        try:
            if self.path.is_symlink() or not self.path.is_file() or self.path.stat().st_size > 2 * 1024 * 1024:
                return
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                return
        except (OSError, UnicodeError, json.JSONDecodeError):
            return
        nodes = payload.get("nodes", {})
        edges = payload.get("edges", [])
        if not isinstance(nodes, dict) or not isinstance(edges, list):
            return
        for node_id, raw in list(nodes.items())[-self.max_nodes:]:
            if not isinstance(raw, dict):
                continue
            try:
                self._nodes[_conversation_id(node_id)] = self._clean_node(node_id, raw)
            except ConversationGraphError:
                continue
        for raw in edges[-self.max_nodes * MAX_EDGES_PER_PAIR:]:
            try:
                self._edges.append(self._clean_edge(raw))
            except ConversationGraphError:
                continue

    def _clean_node(self, node_id: str, raw: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": _conversation_id(node_id),
            "title": str(sanitize_log_text(str(raw.get("title", ""))))[:MAX_TITLE_CHARS],
            "summary": str(sanitize_log_text(str(raw.get("summary", ""))))[:MAX_SUMMARY_CHARS],
            "project_id": str(raw.get("project_id", "")).strip()[:80],
            "created_at": str(raw.get("created_at") or "")[:80],
            "updated_at": str(raw.get("updated_at") or "")[:80],
        }

    @staticmethod
    def _clean_edge(raw: dict[str, Any]) -> dict[str, Any]:
        source = _conversation_id(raw.get("source"))
        target = _conversation_id(raw.get("target"))
        relation = str(raw.get("relation", "")).strip()
        if source == target:
            raise ConversationGraphError("لا تربط محادثة بنفسها.")
        if relation not in RELATION_TYPES:
            raise ConversationGraphError(
                "نوع العلاقة غير معروف. الأنواع: " + ", ".join(sorted(RELATION_TYPES)))
        return {
            "source": source,
            "target": target,
            "relation": relation,
            "evidence": str(sanitize_log_text(str(raw.get("evidence", ""))))[:MAX_NOTE_CHARS],
            "created_by": str(raw.get("created_by", "user")).strip()[:40] or "user",
            "created_at": str(raw.get("created_at") or _now())[:80],
        }

    def _save_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.is_symlink():
            raise OSError("Refusing to replace a symbolic-link conversation graph.")
        fd, name = tempfile.mkstemp(prefix=".conv_graph_", suffix=".tmp",
                                    dir=str(self.path.parent))
        temp_path = Path(name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                json.dump({"version": 1, "nodes": self._nodes, "edges": self._edges},
                          stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self.path)
            if os.name != "nt":
                try:
                    os.chmod(self.path, 0o600)
                except OSError:
                    pass
        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    # ---- nodes
    def register_conversation(self, conversation_id: str, title: str = "",
                              summary: str = "", project_id: str = "",
                              created_at: str = "", updated_at: str = "") -> dict[str, Any]:
        with self._lock:
            node = self._clean_node(conversation_id, {
                "title": title, "summary": summary, "project_id": project_id,
                "created_at": created_at, "updated_at": updated_at or _now(),
            })
            previous = dict(self._nodes)
            self._nodes[node["id"]] = node
            self._prune_locked()
            try:
                self._save_locked()
            except Exception:
                self._nodes = previous
                raise
            return dict(node)

    def _prune_locked(self) -> None:
        while len(self._nodes) > self.max_nodes:
            oldest = min(self._nodes.values(), key=lambda n: n.get("updated_at", ""))
            node_id = oldest["id"]
            del self._nodes[node_id]
            self._edges = [e for e in self._edges if e["source"] != node_id and e["target"] != node_id]

    def node(self, conversation_id: str) -> dict[str, Any]:
        with self._lock:
            key = _conversation_id(conversation_id)
            if key not in self._nodes:
                raise ConversationGraphError("المحادثة غير مسجلة في الفهرس.")
            return dict(self._nodes[key])

    def list_conversations(self, limit: int = 50, project_id: str = "") -> list[dict[str, Any]]:
        with self._lock:
            rows = [dict(n) for n in self._nodes.values()
                    if not project_id or n.get("project_id") == project_id.strip()[:80]]
        rows.sort(key=lambda n: n.get("updated_at", ""), reverse=True)
        return rows[:max(1, min(int(limit), 200))]

    # ---- edges
    def link(self, source: str, target: str, relation: str,
             evidence: str = "", created_by: str = "user") -> dict[str, Any]:
        with self._lock:
            edge = self._clean_edge({"source": source, "target": target,
                                     "relation": relation, "evidence": evidence,
                                     "created_by": created_by})
            key = lambda e: (e["source"], e["target"], e["relation"], e["evidence"])
            duplicates = [e for e in self._edges if key(e) == key(edge)]
            if duplicates:
                return dict(duplicates[0])
            triple_key = lambda e: (e["source"], e["target"], e["relation"])
            same_triple = [e for e in self._edges if triple_key(e) == triple_key(edge)]
            if len(same_triple) >= MAX_EDGES_PER_PAIR:
                raise ConversationGraphError(
                    f"الحد الأقصى {MAX_EDGES_PER_PAIR} أدلة لنفس العلاقة بين المحادثتين.")
            previous = list(self._edges)
            self._edges.append(edge)
            try:
                self._save_locked()
            except Exception:
                self._edges = previous
                raise
            return dict(edge)

    def unlink(self, source: str, target: str, relation: str) -> bool:
        with self._lock:
            before = len(self._edges)
            self._edges = [
                e for e in self._edges
                if not (e["source"] == _conversation_id(source)
                        and e["target"] == _conversation_id(target)
                        and e["relation"] == relation)]
            changed = len(self._edges) != before
            if changed:
                self._save_locked()
            return changed

    def neighbors(self, conversation_id: str, relation: str = "") -> list[dict[str, Any]]:
        with self._lock:
            key = _conversation_id(conversation_id)
            relation = str(relation or "").strip()
            if relation and relation not in RELATION_TYPES:
                raise ConversationGraphError("نوع العلاقة غير معروف.")
            rows = []
            for edge in self._edges:
                if edge["source"] == key:
                    direction, other = "outgoing", edge["target"]
                elif edge["target"] == key:
                    direction, other = "incoming", edge["source"]
                else:
                    continue
                if relation and edge["relation"] != relation:
                    continue
                rows.append({**dict(edge), "direction": direction,
                             "other": other,
                             "other_title": self._nodes.get(other, {}).get("title", "")})
            return rows

    def latest_decision_chain(self, conversation_id: str) -> dict[str, Any]:
        """يمشي على سلسلة supersedes حتى آخر قرار: الأحدث أولًا ثم ما سبقه."""
        with self._lock:
            key = _conversation_id(conversation_id)
            # supersedes: source (الأحدث) -> target (القديم).
            newer_of: dict[str, str] = {}
            older_of: dict[str, str] = {}
            for edge in self._edges:
                if edge["relation"] != "supersedes":
                    continue
                newer_of.setdefault(edge["target"], edge["source"])
                older_of.setdefault(edge["source"], edge["target"])
            newer = key
            up_seen = {key}
            while newer in newer_of and newer_of[newer] not in up_seen:
                newer = newer_of[newer]
                up_seen.add(newer)
            chain = [newer]
            down_seen = {newer}
            older = newer
            while older in older_of and older_of[older] not in down_seen:
                older = older_of[older]
                chain.append(older)
                down_seen.add(older)
            return {
                "latest": newer,
                "is_latest": newer == key,
                "chain": chain,
                "node": dict(self._nodes.get(newer, {})),
            }

    def suggest_links(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """اقتراح محلي بالكلمات المفتاحية على العناوين والملخصات — اقتراح لا ربط."""
        with self._lock:
            query = str(sanitize_log_text(str(query or ""))).strip().lower()[:200]
            if not query:
                return []
            terms = [t for t in re.split(r"\s+", query) if len(t) >= 3][:8]
            scored: list[tuple[int, str]] = []
            for node_id, node in self._nodes.items():
                haystack = (node.get("title", "") + " " + node.get("summary", "")).lower()
                score = sum(1 for term in terms if term in haystack)
                if score:
                    scored.append((score, node_id))
            scored.sort(key=lambda pair: (-pair[0], pair[1]))
            rows = []
            for score, node_id in scored[:max(1, min(int(limit), 20))]:
                rows.append({"conversation_id": node_id, "score": score,
                             **{k: self._nodes[node_id].get(k, "") for k in ("title", "summary", "project_id")}})
            return rows

    def stats(self) -> dict[str, Any]:
        with self._lock:
            by_relation: dict[str, int] = {}
            for edge in self._edges:
                by_relation[edge["relation"]] = by_relation.get(edge["relation"], 0) + 1
            return {"conversations": len(self._nodes),
                    "edges": len(self._edges),
                    "by_relation": dict(sorted(by_relation.items()))}


CONVERSATION_GRAPH = ConversationGraph()

__all__ = ["ConversationGraph", "ConversationGraphError", "RELATION_TYPES",
           "CONVERSATION_GRAPH"]
