import subprocess
from pathlib import Path
from typing import Optional


class GitFoundation:
    def __init__(self, repository: Path):
        self.repository = Path(repository)

    def _run(self, args: list[str], timeout: int = 20) -> str:
        if not self.repository.is_dir():
            raise ValueError("Git repository path does not exist.")
        allowed = {"status", "branch", "log", "diff", "remote", "rev-parse", "show"}
        if not args or args[0] not in allowed:
            raise ValueError("This read-only Git foundation does not allow that command.")
        result = subprocess.run(
            ["git", "-C", str(self.repository), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "Git command failed.")
        return result.stdout

    def status(self) -> str:
        return self._run(["status", "--short", "--branch"])

    def branches(self) -> str:
        return self._run(["branch", "--all", "--no-color"])

    def history(self, limit: int = 20) -> str:
        limit = max(1, min(limit, 100))
        return self._run(["log", "-n", str(limit), "--date=iso", "--pretty=format:%H|%ad|%s"])

    def diff(self, staged: bool = False) -> str:
        args = ["diff", "--stat"]
        if staged:
            args.append("--cached")
        return self._run(args)

    def diff_detail(self, staged: bool = False) -> str:
        args = ["diff"]
        if staged:
            args.append("--cached")
        return self._run(args)

    def current_branch(self) -> str:
        output = self._run(["rev-parse", "--abbrev-ref", "HEAD"]).strip()
        return output
