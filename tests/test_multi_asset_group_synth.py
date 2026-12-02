"""create_multi_workshop_from_group keeps the source row's fields on the synth schedule."""

import rhdp_flow
from rhdp_flow import WorkshopSchedule, create_multi_workshop_from_group


def _labagator_row(**overrides) -> WorkshopSchedule:
    """One-row multi-asset schedule as Labagator exports it (Multi_Asset + Asset_CIs)."""
    fields = dict(
        ci_name="Summit Demo",
        ci="x.parent.event",
        namespace="event-42",
        enable_workshop_interface=True,
        password="pw",
        activity="Brand Event",
        purpose="Red Hat One 2027",
        workshop_name="Summit Demo",
        provisioning_date="12/09/2026 14:30",
        auto_stop="",
        auto_destroy="12/09/2026 20:30",
        session_date="2026-09-12",
        session_start="14:30",
        event_id="42",
        event_name="Red Hat One",
        lab_code="LB2047",
        is_multi_asset=True,
        asset_cis="a.child1.event,b.child2.prod",
        multi_workshop_name="Summit Demo",
        salesforce_ids="701Pe00000wHJg2IAG",
        salesforce_type="campaign",
        redirect=False,
        catalog_namespace="babylon-catalog-event",
    )
    fields.update(overrides)
    return WorkshopSchedule(**fields)


def _capture_synth(monkeypatch) -> dict:
    captured: dict = {}

    def fake_create(schedule, config, **kwargs):
        captured["schedule"] = schedule
        return "mw-name"

    monkeypatch.setattr(rhdp_flow, "create_multi_workshop", fake_create)
    return captured


def test_synth_keeps_fields_create_multi_workshop_reads(monkeypatch):
    """lab_code, redirect and salesforce_type reach create_multi_workshop unchanged."""
    captured = _capture_synth(monkeypatch)
    assert create_multi_workshop_from_group([_labagator_row()], config=object()) == "mw-name"
    synth = captured["schedule"]
    assert synth.lab_code == "LB2047"
    assert synth.redirect is False
    assert synth.salesforce_type == "campaign"
    assert synth.event_name == "Red Hat One"
    assert synth.is_multi_asset is True
    assert synth.asset_cis == "a.child1.event,b.child2.prod"


def test_synth_does_not_apply_parent_catalog_namespace_to_every_asset(monkeypatch):
    """A row-level Catalog_Namespace must not override each asset's own namespace.

    create_workshop_with_ui applies an explicit catalog namespace to every asset
    Workshop, so carrying the parent row's value would mislabel assets that live
    in a different catalog (e.g. one .event and one .prod asset).
    """
    captured = _capture_synth(monkeypatch)
    create_multi_workshop_from_group([_labagator_row()], config=object())
    assert captured["schedule"].catalog_namespace == ""
