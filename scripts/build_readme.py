"""Regenerate the auto-filled sections of README.md from _data/*.yml.

The website and the README share one source of truth: the YAML files in
_data/. Anything between a pair of markers like

    <!-- AUTO:projects:start -->
    ...
    <!-- AUTO:projects:end -->

is rewritten by this script. Everything outside the markers is yours to
edit by hand.

Run locally:   python scripts/build_readme.py
On GitHub:     .github/workflows/update-readme.yml runs it on every push
               that changes _data/, and commits the result.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "_data"
README = ROOT / "README.md"
SITE = "https://favour-pere.github.io"

STATUS_LABEL = {"completed": "Shipped", "in-progress": "In progress", "planned": "Planned"}
TRACK_EMOJI = {"analysis": "📊", "science": "🧠", "engineering": "🛠️"}


def load(name: str):
    with open(DATA / f"{name}.yml", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def cell(text) -> str:
    """Make a value safe for a one-line Markdown table cell."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def link(label: str, url: str | None) -> str:
    return f"[{label}]({url})" if url else ""


def progress(goals: list[dict]) -> tuple[int, int, str]:
    total = len(goals)
    done = sum(1 for g in goals if g.get("done"))
    width = 10
    filled = round(width * done / total) if total else 0
    return done, total, "▰" * filled + "▱" * (width - filled)


def track_names(profile: dict) -> dict[str, str]:
    return {t["id"]: t["name"] for t in profile.get("tracks", [])}


# ---------------------------------------------------------------- sections


def section_about(profile: dict) -> str:
    lines = [f"> **{profile['headline']}** {cell(profile['intro'])}", ""]
    for para in profile.get("about", []):
        lines += [cell(para), ""]
    lines.append("**What I work on**")
    lines.append("")
    for t in profile.get("tracks", []):
        lines.append(f"- {TRACK_EMOJI.get(t['id'], '•')} **{t['name']}**: {cell(t['blurb'])}")
    lines += ["", f"🎯 Mantra: *“{profile.get('mantra', '')}”*"]
    return "\n".join(lines)


def section_projects(profile: dict, projects: list[dict]) -> str:
    names = track_names(profile)
    shipped = [p for p in projects if p.get("status") == "completed"]
    lab = [p for p in projects if p.get("status") == "in-progress"] + [
        p for p in projects if p.get("status") == "planned"
    ]

    out = [f"### ✅ Shipped ({len(shipped)})", ""]
    if shipped:
        out += ["| Project | Track | What it does | Tools | Links |", "|---|---|---|---|---|"]
        for p in shipped:
            links = " · ".join(
                x
                for x in (
                    link("Code", p.get("repo")),
                    link("Demo", p.get("demo")),
                    link("Write-up", p.get("article")),
                )
                if x
            )
            out.append(
                f"| **{cell(p['title'])}**<br><sub>{cell(p.get('completed'))}</sub> "
                f"| {TRACK_EMOJI.get(p['track'], '')} {names.get(p['track'], p['track'])} "
                f"| {cell(p.get('summary'))} "
                f"| {cell(', '.join(p.get('tools', [])))} "
                f"| {links or '—'} |"
            )
    else:
        out.append("_Nothing shipped yet. See the lab below._")

    out += ["", f"### 🧪 In the lab ({len(lab)})", ""]
    out.append(
        "Projects I'm working on or have planned. Each one lists what I want to learn; "
        "when it's finished it moves up to **Shipped** with its GitHub repo."
    )
    out.append("")
    if lab:
        out += [
            "| Project | Track | Status | Target | Learning progress | Repo |",
            "|---|---|---|---|---|---|",
        ]
        for p in lab:
            done, total, bar = progress(p.get("goals", []))
            out.append(
                f"| **{cell(p['title'])}** "
                f"| {TRACK_EMOJI.get(p['track'], '')} {names.get(p['track'], p['track'])} "
                f"| {STATUS_LABEL.get(p.get('status'), p.get('status'))} "
                f"| {cell(p.get('target'))} "
                f"| `{bar}` {done}/{total} "
                f"| {link('Repo', p.get('repo')) or '—'} |"
            )
        out += ["", "<details><summary><b>What each project will teach me</b></summary>", ""]
        for p in lab:
            out.append(f"**{cell(p['title'])}**")
            if p.get("question"):
                out.append(f"*{cell(p['question'])}*")
            out.append("")
            for g in p.get("goals", []):
                out.append(f"- [{'x' if g.get('done') else ' '}] {cell(g.get('text'))}")
            out.append("")
        out.append("</details>")
    return "\n".join(out)


def section_toolkit(skills: dict) -> str:
    out = ["| Area | Using today | Learning now |", "|---|---|---|"]
    for grp in skills.get("groups", []):
        using = [cell(i["name"]) for i in grp.get("items", []) if i.get("level") == "using"]
        learning = [cell(i["name"]) for i in grp.get("items", []) if i.get("level") == "learning"]
        out.append(
            f"| **{cell(grp['group'])}** | {', '.join(using) or '—'} | {', '.join(learning) or '—'} |"
        )
    if skills.get("software_background"):
        out += ["", f"<sub>{cell(skills['software_background'])}</sub>"]
    return "\n".join(out)


def section_journey(journey: list[dict]) -> str:
    out = []
    for j in journey:
        out.append(f"- **{cell(j['when'])}: {cell(j['title'])}**. {cell(j.get('text'))}")
    return "\n".join(out)


def section_writing(writing: dict) -> str:
    out = []
    for a in writing.get("articles", []):
        out.append(f"- [{cell(a['title'])}]({a['url']}) <sub>{cell(a.get('date'))} · {cell(a.get('platform'))}</sub>")
    plats = " · ".join(link(p["name"], p["url"]) for p in writing.get("platforms", []))
    if plats:
        out += ["", f"More on {plats}."]
    return "\n".join(out)


def section_contact(profile: dict) -> str:
    out = [f"- 📧 **Email**: [{profile['email']}](mailto:{profile['email']})"]
    for l in profile.get("links", []):
        out.append(f"- **{l['name']}**: [{l.get('handle') or l['url']}]({l['url']})")
    out.append(f"- 🌐 **Portfolio**: [{SITE.removeprefix('https://')}]({SITE})")
    return "\n".join(out)


# ---------------------------------------------------------------- main


def replace_block(text: str, name: str, body: str) -> str:
    pattern = re.compile(
        rf"(<!-- AUTO:{name}:start -->)(.*?)(<!-- AUTO:{name}:end -->)", re.DOTALL
    )
    if not pattern.search(text):
        print(f"warning: markers for '{name}' not found in README.md", file=sys.stderr)
        return text
    return pattern.sub(lambda m: f"{m.group(1)}\n{body.strip()}\n{m.group(3)}", text)


def main() -> int:
    profile = load("profile")
    projects = load("projects") or []
    skills = load("skills")
    journey = load("journey") or []
    writing = load("writing")

    text = README.read_text(encoding="utf-8")
    original = text
    text = replace_block(text, "about", section_about(profile))
    text = replace_block(text, "projects", section_projects(profile, projects))
    text = replace_block(text, "toolkit", section_toolkit(skills))
    text = replace_block(text, "journey", section_journey(journey))
    text = replace_block(text, "writing", section_writing(writing))
    text = replace_block(text, "contact", section_contact(profile))

    if text != original:
        README.write_text(text, encoding="utf-8", newline="\n")
        print("README.md updated")
    else:
        print("README.md already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
