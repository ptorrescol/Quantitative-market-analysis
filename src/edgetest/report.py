"""Small Markdown helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd


def fmt(v) -> str:
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "NO"
    if v is None or (isinstance(v, (float, np.floating)) and not np.isfinite(v)):
        return "–"
    if isinstance(v, (float, np.floating)):
        return f"{v:.4g}" if abs(v) < 0.1 else f"{v:,.2f}"
    return str(v)


def md_table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    rule = "|" + "---|" * len(df.columns)
    return "\n".join([head, rule] + ["| " + " | ".join(fmt(v) for v in r) + " |"
                                     for r in df.itertuples(index=False)])
