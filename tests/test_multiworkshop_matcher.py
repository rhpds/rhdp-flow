"""QA must compare a schedule against ITS MultiWorkshop, not the first one listed."""

from types import SimpleNamespace

import pytest

from rhdp_flow import _match_multiworkshop


def _mw(name, display, seats):
    return {
        "metadata": {"name": name},
        # Flow hardcodes spec.name on every MW it creates — the old matcher keyed on this.
        "spec": {"name": "automation", "displayName": display, "numberSeats": seats},
    }


def _schedule(workshop_name):
    return SimpleNamespace(workshop_name=workshop_name)


def test_matches_by_display_name_not_the_first_multiworkshop():
    mws = [
        _mw("automation-aaa", "LB2047A - RHEL Image Mode", 60),
        _mw("automation-bbb", "LB2062a: Zero-CVE", 120),
    ]
    got = _match_multiworkshop(mws, _schedule("LB2062a: Zero-CVE"))
    assert got["spec"]["numberSeats"] == 120


def test_shared_spec_name_does_not_match_a_stranger():
    """Every MW carries spec.name='automation'; that must never select one."""
    mws = [_mw("automation-aaa", "Some Other Lab", 60)]
    assert _match_multiworkshop(mws, _schedule("LB2062a: Zero-CVE")) is None


def test_resource_name_is_a_fallback():
    mws = [{"metadata": {"name": "automation-bbb"}, "spec": {"name": "automation"}}]
    got = _match_multiworkshop(mws, _schedule("automation-bbb"))
    assert got is mws[0]


def test_empty_workshop_name_matches_nothing():
    mws = [_mw("automation-aaa", "LB2062a: Zero-CVE", 120)]
    assert _match_multiworkshop(mws, _schedule("")) is None
