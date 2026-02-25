import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from core.contracts import Provider

_HTTPS_RE = re.compile(r"^https://github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?/?$")
_SSH_RE = re.compile(r"^git@github\.com:(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?$")


class GitHubProvider(Provider):
    def __init__(self, repo_url: str, branch: str = "main") -> None:
        self.repo_url = repo_url
        self.branch = branch
        self._tmp_dir: TemporaryDirectory[str] | None = None
        self._resolved_root: str | None = None

    def resolve(self) -> str:
        if self._resolved_root is not None:
            return self._resolved_root

        clone_url = self._validated_url()

        if shutil.which("git") is None:
            raise RuntimeError("git executable not found in PATH")

        self._tmp_dir = TemporaryDirectory(prefix="codecat-github-")
        clone_target = self._tmp_dir.name

        command = [
            "git",
            "clone",
            "--depth=1",
            "--single-branch",
        ]
        if self.branch:
            command.extend(["--branch", self.branch])
        command.extend([clone_url, clone_target])

        try:
            subprocess.run(command, capture_output=True, check=True, text=True)
        except subprocess.CalledProcessError as exc:
            stderr_text = (exc.stderr or "").strip()
            reason = stderr_text.splitlines()[-1] if stderr_text else "unknown git error"
            raise RuntimeError(f"Failed to clone GitHub repository: {reason}") from exc

        self._resolved_root = str(Path(clone_target).resolve())
        return self._resolved_root

    def cleanup(self) -> None:
        if self._tmp_dir is not None:
            self._tmp_dir.cleanup()
            self._tmp_dir = None
            self._resolved_root = None

    def _validated_url(self) -> str:
        if _HTTPS_RE.match(self.repo_url) or _SSH_RE.match(self.repo_url):
            return self.repo_url

        raise ValueError(
            "invalid GitHub URL. Expected one of: https://github.com/<owner>/<repo>[.git] or "
            "git@github.com:<owner>/<repo>[.git]"
        )
