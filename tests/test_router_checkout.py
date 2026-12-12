"""`router.checkout`: a checkout runs the router out of its submodule."""

import sys

import pytest

from router import checkout
from router.session import data_source

needs_submodule = pytest.mark.skipif(
    checkout.SUBMODULE is None, reason="vendor/electric-router is not checked out")


@needs_submodule
def test_the_submodule_leads_a_browser_copy(monkeypatch):
    assert checkout.SUBMODULE is not None
    source = str(checkout.SUBMODULE / "src")
    # Where the editable install's .pth puts it: behind `src/`, and so behind
    # any `src/erouter` a browser build left there.
    monkeypatch.setattr(sys, "path", ["src", "lib", source])
    checkout.import_from_submodule()
    assert sys.path == [source, "src", "lib"]


@needs_submodule
async def test_a_checkout_warms_from_the_submodules_caches():
    assert checkout.SUBMODULE is not None
    quoter = await data_source().load("quoter/RouteQuoter.runtime.hex")
    expected = checkout.SUBMODULE / "data/quoter/RouteQuoter.runtime.hex"
    assert quoter == expected.read_bytes()


def test_a_bundle_runs_its_own_copy(monkeypatch):
    from router import session

    monkeypatch.setattr(checkout, "SUBMODULE", None)
    monkeypatch.setattr(session, "SUBMODULE", None)
    monkeypatch.setattr(sys, "path", ["src"])
    checkout.import_from_submodule()
    assert sys.path == ["src"]
    assert data_source()._root.parts[-3:] == ("src", "assets", "router")
