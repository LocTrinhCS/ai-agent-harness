"""Markdown SKILL.md loader and trigger matcher."""

from __future__ import annotations

from pathlib import Path

from .types import Skill


class SkillLoader:
    """Loads `SKILL.md` files with simple YAML-like frontmatter and matches them to prompts."""

    def __init__(self) -> None:
        self._skills: list[Skill] = []

    def add(self, skill: Skill) -> None:
        self._skills.append(skill)

    def load_file(self, path: str | Path) -> Skill:
        skill_path = Path(path)
        raw = skill_path.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(raw)
        name = meta.get("name") or skill_path.parent.name
        description = meta.get("description", "")
        raw_triggers = meta.get("triggers", "")
        triggers = tuple(t.strip().lower() for t in raw_triggers.split(",") if t.strip())
        skill = Skill(
            name=name,
            description=description,
            triggers=triggers,
            body=body.strip(),
            source_path=str(skill_path),
        )
        self._skills.append(skill)
        return skill

    def load_directory(self, directory: str | Path) -> list[Skill]:
        root = Path(directory)
        loaded: list[Skill] = []
        if not root.exists():
            return loaded
        for skill_file in sorted(root.rglob("SKILL.md")):
            loaded.append(self.load_file(skill_file))
        return loaded

    def match(self, prompt: str) -> list[Skill]:
        lowered = prompt.lower()
        return [
            s
            for s in self._skills
            if any(trigger in lowered for trigger in s.triggers)
        ]

    @property
    def skills(self) -> list[Skill]:
        return list(self._skills)


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}, text
    meta: dict[str, str] = {}
    end_idx = -1
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
        if ":" in lines[idx]:
            key, value = lines[idx].split(":", 1)
            meta[key.strip().lower()] = value.strip()
    if end_idx == -1:
        return {}, text
    return meta, "\n".join(lines[end_idx + 1 :])
