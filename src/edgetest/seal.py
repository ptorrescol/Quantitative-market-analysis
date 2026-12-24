"""The holdout seal.

Data is cut at the holdout start before anything else touches it. Opening the
holdout needs a registered hypothesis, works once per hypothesis, and is
written down *before* the data is shown.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import REPO, Protocol, code_version


class SealError(RuntimeError):
    pass


@dataclass(frozen=True)
class Seal:
    """`cutoff` is the first date that may NOT be read (None = holdout open)."""
    cutoff: pd.Timestamp | None
    hypothesis: str | None = None

    @property
    def is_open(self) -> bool:
        return self.cutoff is None

    def check(self, dates) -> None:
        """Last line of defence: raise if any date is sealed."""
        if self.cutoff is None or len(dates) == 0:
            return
        latest = pd.Timestamp(pd.Series(dates).max())
        if latest >= self.cutoff:
            raise SealError(f"Sealed data reached the analysis: {latest.date()} >= {self.cutoff.date()}")


def closed(protocol: Protocol) -> Seal:
    return Seal(protocol.date("holdout_start"))


def find_registration(hypothesis: str, repo: Path = REPO) -> Path:
    if not re.fullmatch(r"H\d{3}", hypothesis):
        raise SealError(f"'{hypothesis}' is not a hypothesis id (H followed by three digits)")
    files = sorted((repo / "hypotheses").glob(f"{hypothesis}-*.md"))
    if len(files) != 1:
        raise SealError(f"{hypothesis} needs exactly one registration in hypotheses/, found {len(files)}")
    return files[0]


def opened(repo: Path = REPO) -> set[str]:
    """Hypotheses whose holdout was opened in an earlier, recorded run."""
    md = repo / "hypotheses" / "UNSEAL_LOG.md"
    return set(re.findall(r"^\|[^|]*\|\s*(H\d{3})\s*\|", md.read_text(encoding="utf-8"), re.M)) if md.exists() else set()


def unseal(protocol: Protocol, hypothesis: str, state_dir: Path, repo: Path = REPO) -> Seal:
    """Open the holdout once for one registered hypothesis."""
    find_registration(hypothesis, repo)
    log = Path(state_dir) / "unseal_log.jsonl"
    md = repo / "hypotheses" / "UNSEAL_LOG.md"
    used = opened(repo)
    if log.exists():
        used |= {json.loads(x)["hypothesis"] for x in log.read_text().splitlines() if x.strip()}
    if hypothesis in used:
        raise SealError(f"The holdout was already opened for {hypothesis}; a second look is a protocol violation")
    now = datetime.now(timezone.utc)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"hypothesis": hypothesis, "at": now.isoformat(), "commit": code_version()}) + "\n")
    if md.exists():
        with open(md, "a", encoding="utf-8") as fh:
            fh.write(f"| {now.date()} | {hypothesis} | {code_version()} | (pending) |\n")
    return Seal(None, hypothesis)
