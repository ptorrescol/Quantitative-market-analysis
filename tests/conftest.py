import os

import numpy as np
import pytest

from edgetest import fundamentals as fnd
from edgetest.config import load_data_config, load_protocol
from edgetest.db import Database
from edgetest.extra import add_extra
from edgetest.panel import build_panel
from edgetest.seal import closed
from edgetest.signals import add_standard
from edgetest.synthetic import write_market

os.environ.setdefault("EDGETEST_CHART_KERNELS", "60")         # the chart reader with 2,000 detectors is for real data


os.environ.pop("EDGETEST_EXTRA_ROOT", None)           # tests never read the real outside data


@pytest.fixture(scope="session")
def protocol():
    return load_protocol()


@pytest.fixture
def rng():
    return np.random.default_rng(0)


class Market:
    """A simulated database run through the whole pipeline."""

    def __init__(self, root, protocol, seal=None, **kw):
        self.root = root
        self.truth = write_market(root, **kw)
        self.db = Database(load_data_config(root=root), seal or closed(protocol), protocol.date("history_start"))
        panel, self.delist = build_panel(self.db, protocol)
        clean, self.cleaning = fnd.clean(fnd.load(self.db), protocol)
        self.statements = fnd.add_ratios(clean)
        self.panel = add_extra(self.db, add_standard(panel, self.statements, protocol))


@pytest.fixture(scope="session")
def market(tmp_path_factory, protocol):
    return Market(tmp_path_factory.mktemp("mkt"), protocol)


@pytest.fixture(scope="session")
def make_market(tmp_path_factory, protocol):
    return lambda **kw: Market(tmp_path_factory.mktemp("mkt"), protocol, **kw)
