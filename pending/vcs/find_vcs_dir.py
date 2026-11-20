from pathlib import Path

VCS_DIR_NAME = ".vcs"

def find_vcs_dir(start: Path) -> Path | None:
    current = Path(start).resolve()

    for candidate in (current, *current.parents):
        vcs = candidate / VCS_DIR_NAME
        if vcs.is_dir():
            return vcs

    return None


