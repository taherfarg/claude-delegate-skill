"""delegate doctor reports which product-playbook skills are missing (a warning, never a failure)."""
from pathlib import Path

from delegate import setup
from delegate.cli import main


def _skill(root: Path, *parts: str) -> None:
    d = root.joinpath(*parts)
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")


def _all_names():
    return {n for _, names in setup.PLAYBOOK_SKILLS for n in names}


def test_empty_home_reports_every_group(tmp_path):
    missing = dict(setup.missing_playbook_skills(tmp_path))
    assert len(missing) == len(setup.PLAYBOOK_SKILLS)
    superpowers = next(src for src in missing if "superpowers" in src)
    assert "writing-plans" in missing[superpowers]


def test_finds_skills_in_every_install_location(tmp_path):
    names = sorted(_all_names())
    roots = [
        (".claude", "skills"),
        (".claude", "plugins", "cache", "official", "superpowers", "7.0.2", "skills"),
        (".claude", "plugins", "synced", "abc", "engineering", "skills"),
        (".agents", "skills"),
    ]
    for i, name in enumerate(names):
        _skill(tmp_path, *roots[i % len(roots)], name)
    assert setup.missing_playbook_skills(tmp_path) == []


def test_marketplace_copies_are_not_installed(tmp_path):
    for name in _all_names():
        _skill(tmp_path, ".claude", "plugins", "marketplaces", "official", "plugins", "p", "skills", name)
    assert len(setup.missing_playbook_skills(tmp_path)) == len(setup.PLAYBOOK_SKILLS)


def test_doctor_warns_but_still_passes(repo, fakes, monkeypatch, capsys, tmp_path):
    home = tmp_path / "home"
    _skill(home, ".claude", "skills", "brainstorming")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.chdir(repo)
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "WARN skills missing" in out
    assert "writing-plans" in out
    assert "brainstorming" not in out.split("WARN", 1)[1].split("\n")[0]


def test_doctor_all_skills_present(repo, fakes, monkeypatch, capsys, tmp_path):
    home = tmp_path / "home"
    for name in _all_names():
        _skill(home, ".claude", "skills", name)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.chdir(repo)
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "PASS skills" in out
    assert "WARN" not in out
