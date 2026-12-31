"""Repository root detection and library path helpers."""
from pathlib import Path


def repo_root(start: Path | None = None) -> Path:
    """Nearest ancestor of `start` that holds both `profile/` and `src/`.

    Default start is the working directory, so CI can run base-branch code (PYTHONPATH) against
    the PR-head checkout (cwd); outside a checkout it falls back to this file's location.
    """
    candidates = (start,) if start else (Path.cwd(), Path(__file__))
    for here in (c.resolve() for c in candidates):
        for p in (here, *here.parents):
            if (p / "profile").is_dir() and (p / "src").is_dir():
                return p
    raise FileNotFoundError(f"no repository root above {candidates}")


ROOT = repo_root()


def library_dir(family: str) -> Path:
    """`family` is the library path, e.g. "highway/cut_in_lht"."""
    return ROOT / "library" / family


def family_name(family: str) -> str:
    return family.rstrip("/").split("/")[-1]


def logical_path(family: str) -> Path:
    return library_dir(family) / f"{family_name(family)}.osc"


def concrete_dir(family: str) -> Path:
    return library_dir(family) / "concrete"


def tests_dir(family: str) -> Path:
    return library_dir(family) / "tests"


def manifest_path(family: str) -> Path:
    return library_dir(family) / "manifest.yaml"


def evidence_dir() -> Path:
    return ROOT / "evidence"


def request_dir(request_id: str) -> Path:
    return evidence_dir() / "requests" / request_id


def rel(path: Path | str) -> str:
    """Repo-relative POSIX path (absolute paths outside the repo are returned unchanged)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()
