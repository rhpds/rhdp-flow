"""Grouped multi-asset CSV rows must form one MultiWorkshop.

Approach 2 of the CSV spec: several rows share ``Multi_Workshop_Name`` and carry
no ``Multi_Asset`` flag. Deploy only groups schedules where ``is_multi_asset`` is
set, so the parser promotes the group; without it Flow created one standalone
Workshop per row (no MultiWorkshop, therefore no MultiWorkshop lock label).
"""
import tempfile
import textwrap

from rhdp_flow import read_csv_input

HEADER = (
    "CI Name,CI,Namespace,Users,Enable_workshop_interface,Instances,Password,"
    "Activity,Purpose,Workshop Name,Provisioning Date (UTC),Auto-stop (UTC),"
    "Auto-destroy (UTC),Multi_Workshop_Name\n"
)


def _write(text: str) -> str:
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
    handle.write(textwrap.dedent(text))
    handle.close()
    return handle.name


def test_grouped_rows_are_promoted_to_multi_asset():
    path = _write(
        HEADER
        + "A,zt-ansiblebu.lab-2.event,user-test,1,True,1,pw,Admin,QA,A,02/12/2026 15:00,"
        "02/12/2026 23:00,03/12/2026 15:00,summit-group\n"
        + "B,zt-ansiblebu.lab-3.event,user-test,1,True,1,pw,Admin,QA,B,02/12/2026 15:00,"
        "02/12/2026 23:00,03/12/2026 15:00,summit-group\n"
    )
    schedules = read_csv_input(path)

    assert len(schedules) == 2
    assert all(s.is_multi_asset for s in schedules)
    assert all(s.multi_workshop_name == "summit-group" for s in schedules)
    assert "zt-ansiblebu.lab-2.event" in schedules[0].asset_cis
    assert "zt-ansiblebu.lab-3.event" in schedules[0].asset_cis


def test_single_row_multi_workshop_name_is_not_promoted():
    """One row must stay a normal Workshop — a 1-asset MultiWorkshop is pointless."""
    path = _write(
        HEADER
        + "A,zt-ansiblebu.lab-2.event,user-test,1,True,1,pw,Admin,QA,A,02/12/2026 15:00,"
        "02/12/2026 23:00,03/12/2026 15:00,summit-solo\n"
    )
    schedules = read_csv_input(path)

    assert len(schedules) == 1
    assert schedules[0].is_multi_asset is False
