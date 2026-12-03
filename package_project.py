"""Build the coursework submission archive without local caches or tools."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "hw6-submission.zip"
INCLUDED_PATHS = (
    ".github",
    "server",
    "src",
    "tests",
    ".flake8",
    ".gitignore",
    "GitHubURL.txt",
    "pyrefly.toml",
    "pytest.ini",
    "requirements.txt",
    "requirements-dev.txt",
    "README.md",
    "report.md",
    "vulture_whitelist.py",
    "package_project.py",
    "publish-to-github.ps1",
)
EXCLUDED_PARTS = {".git", ".pytest_cache", ".venv", "__pycache__"}


def project_files() -> list[Path]:
    files = []
    for relative_path in INCLUDED_PATHS:
        path = ROOT / relative_path
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(
                candidate
                for candidate in path.rglob("*")
                if candidate.is_file()
                and not EXCLUDED_PARTS.intersection(candidate.parts)
                and candidate.suffix != ".pyc"
                and (relative_path != "server" or candidate.suffix == ".jar")
            )
    return sorted(files)


def main() -> None:
    files = project_files()
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    print(f"Created {ARCHIVE.name} with {len(files)} files")


if __name__ == "__main__":
    main()
