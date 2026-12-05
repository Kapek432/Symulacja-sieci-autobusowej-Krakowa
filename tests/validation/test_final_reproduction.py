"""Integralność pakietu odtwarzania i izolacja publikacji."""

import importlib.util
import json
from pathlib import Path

import pytest

from krakbus.calib.snapshot import sha256

SCRIPT = Path(__file__).parents[2] / "tools/reproduce_final.py"


def module():
    spec = importlib.util.spec_from_file_location("reproduce_final", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_verifier_rejects_missing_changed_and_outside_paths(tmp_path):
    f = tmp_path / "file"
    f.write_text("original")
    verify = module().verify_files
    verify(tmp_path, {"file": sha256(f)})
    with pytest.raises(ValueError):
        verify(tmp_path, {"../outside": "bad"})
    with pytest.raises(ValueError):
        verify(tmp_path, {"missing": "bad"})
    f.write_text("modified")
    with pytest.raises(ValueError):
        verify(tmp_path, {"file": "expected"})


def test_report_runs_in_copy_and_does_not_overwrite_checkout(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    for folder in ["src", "tools/reports", "configs", "docs/results"]:
        (repo / folder).mkdir(parents=True)
    original = repo / "docs/results/result.md"
    original.write_text("original")
    (repo / "README.md").write_text("instrukcja odtwarzania")
    publication_index = repo / "docs/benchmarks/final-v1/publication-index.json"
    publication_index.parent.mkdir(parents=True)
    publication_index.write_text("{}")
    local_materials = (
        "AGENTS.md",
        "CLAUDE.md",
        "docs/DZIENNIK.md",
        "docs/meetings/spotkanie/README.md",
        "docs/materialy/PUNKTY_DO_SPOTKANIA.md",
        "docs/milestones/README.md",
        "docs/superpowers/specs/projekt.md",
        "docs/results/FINAL_NIEAKTUALNY.md",
        "docs/results/PONOWIONE_EKSPERYMENTY_DES.md",
        "local/archiwum-dokumentacji/docs/results/stary.md",
    )
    for name in local_materials:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("notatki lokalne")
    publisher = repo / "tools/reports/demo.py"
    publisher.write_text(
        "from pathlib import Path\n"
        "Path('docs/results/result.md').write_text('regenerated')\n"
        "Path('docs/results/FINAL_NOWY.md').write_text('generated report')\n"
    )
    panel = repo / "apps/panel-walidacji"
    (panel / "src").mkdir(parents=True)
    (panel / "src/main.tsx").write_text("panel")
    (panel / "dist").mkdir()
    (panel / "dist/index.html").write_text("local build")
    out = tmp_path / "report"
    tool = module()
    files = dict(tool.public_files(repo))
    assert "docs/results/result.md" in files
    assert files["docs/benchmarks/final-v1/publication-index.json"] == publication_index
    tool.report_stage(repo, tmp_path / "data", out, ["demo.py"])
    assert original.read_text() == "original"
    assert (out / "docs/results/result.md").read_text() == "regenerated"
    assert (out / "docs/results/FINAL_NOWY.md").read_text() == "generated report"
    assert (out / "README.md").read_text() == "instrukcja odtwarzania"
    assert (out / "apps/panel-walidacji/src/main.tsx").read_text() == "panel"
    assert not (out / "apps/panel-walidacji/dist").exists()
    for name in local_materials:
        assert name not in files
        assert (repo / name).read_text() == "notatki lokalne"
        assert not (out / name).exists()
    with pytest.raises(FileExistsError):
        module().report_stage(repo, tmp_path / "data", out, ["demo.py"])


def test_archive_verification_detects_changed_payload(tmp_path):
    import io
    import tarfile

    pub = tmp_path / "bundle.tar.gz"
    record = {"files": {"README.md": "not-the-payload-hash"}}
    with tarfile.open(pub, "w:gz") as tar:
        for name, body in [
            ("bundle-manifest.json", json.dumps(record).encode()),
            ("README.md", b"data"),
        ]:
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    with pytest.raises(ValueError):
        module().verify_archive(pub)


def test_archive_roundtrip_includes_manifest_and_preserves_existing_output(tmp_path):
    repo, data = tmp_path / "repo", tmp_path / "data"
    (repo / "docs/benchmarks/final-v1").mkdir(parents=True)
    data.mkdir()
    (repo / "README.md").write_text("source")
    (data / "result.json").write_text('{"value": 7}')
    record = {
        "files": {"README.md": sha256(repo / "README.md")},
        "data_files": {"result.json": sha256(data / "result.json")},
        "excluded": [],
    }
    (repo / module().MANIFEST).write_text(json.dumps(record))
    output = tmp_path / "bundle.tar.gz"
    module().make_archive(repo, data, output, record)
    checked = module().verify_archive(output)
    assert checked["files"] == 3
    assert checked["sha256"] == sha256(output)
    with pytest.raises(FileExistsError):
        module().make_archive(repo, data, output, record)


def test_extended_archive_keeps_both_generations_separate(tmp_path):
    tool = module()
    repo, base, extended = (tmp_path / key for key in ("repo", "base", "extended"))
    (repo / tool.MANIFEST).parent.mkdir(parents=True)
    base.mkdir()
    (extended / "queue-logs").mkdir(parents=True)
    (base / "results.json").write_text("base")
    (extended / "results.json").write_text("extended")
    (extended / "queue-logs/worker.log").write_text("worker")
    (extended / "inherited").symlink_to(base, target_is_directory=True)
    record = tool.lock(repo, base, extended)
    assert list(record["data_files"]) == ["results.json"]
    assert list(record["extended_data_files"]) == ["results.json"]
    output = tmp_path / "extended.tar.gz"
    tool.make_archive(repo, base, output, record, extended=extended)
    assert tool.verify_archive(output)["files"] == 3


@pytest.mark.parametrize("location", ["docs/reproduced", "data/output"])
def test_report_rejects_output_inside_sources_before_creating_files(tmp_path, location):
    repo = tmp_path / "repo"
    repo.mkdir()
    for folder in ["src", "tools", "configs", "docs", "data"]:
        (repo / folder).mkdir()
    before = sorted(str(p.relative_to(repo)) for p in repo.rglob("*"))
    with pytest.raises(ValueError, match="Katalog wyjściowy"):
        module().report_stage(repo, repo / "data", repo / location, publishers=[])
    assert sorted(str(p.relative_to(repo)) for p in repo.rglob("*")) == before


def test_public_inventory_excludes_local_latex_build_outputs(tmp_path):
    for folder in ["src", "tools", "tests", "configs", "docs/raport/generated"]:
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "docs/raport/main.tex").write_text("source")
    (tmp_path / "docs/raport/main.pdf").write_bytes(b"local preview")
    (tmp_path / "docs/raport/generated/results.tex").write_text("old build")
    files = dict(module().public_files(tmp_path))
    assert "docs/raport/main.tex" in files
    assert "docs/raport/main.pdf" not in files
    assert "docs/raport/generated/results.tex" not in files


def test_public_inventory_includes_panel_sources_only(tmp_path):
    prefix = "apps/panel-walidacji/"
    sources = ["package-lock.json", "src/main.tsx", "src/style.css"]
    local = ["node_modules/react/package.json", "dist/index.html"]
    for name in sources + local:
        path = tmp_path / (prefix + name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    assert set(dict(module().public_files(tmp_path))) == {
        prefix + name for name in sources
    }
