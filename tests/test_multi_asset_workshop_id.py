"""MultiWorkshop asset entries must not carry the Flow shell's workshopId.

Babylon replaces Flow shells with its own owned Workshops and keeps any
pre-seeded workshopId; once Flow deletes the shell, a seeded id is a dead
/workshop/<id> link on the /event page.
"""

from rhdp_flow import _multi_asset_entry


def test_asset_entry_omits_workshop_id():
    entry = _multi_asset_entry(
        "rh1-2027.lb2047a-rhel-image-mode.event",
        "automation-2qpfv-rh1-2027.lb2047a-rhel-image-mode.event-j6len",
        "babylon-catalog-event",
        "rh1-2027.lb2047a-rhel-image-mode.event",
    )
    assert "workshopId" not in entry


def test_asset_entry_keeps_identity_fields():
    entry = _multi_asset_entry("ci-a", "shell-a", "babylon-catalog-event", "CI A")
    assert entry == {
        "displayName": "CI A",
        "key": "ci-a",
        "name": "shell-a",
        "namespace": "babylon-catalog-event",
        "type": "Workshop",
    }
