"""Provision Concurrency / Provision Start Interval plumbing.

Babylon's WorkshopProvision exposes ``spec.concurrency`` ("Provision Concurrency")
and ``spec.startDelay`` ("Provision Start Interval", seconds). Labagator owns the
per-lab values; the Flow CSV carries them per row.
"""

import os

from rhdp_flow import (
    DEFAULT_PROVISION_START_INTERVAL,
    build_resource_claim_payload,
    build_workshop_provision_dict,
    read_csv_input,
)
from tests.conftest import make_config, make_schedule, write_csv_tempfile

HEADERS = (
    "CI Name,CI,Namespace,Users,Enable_workshop_interface,Password,Activity,Purpose,"
    "Workshop Name,Provisioning Date (UTC),Auto-stop (UTC),Auto-destroy (UTC)"
)
VALUES = (
    "Lab,openshift-cnv.ocp-virt-roadshow-multi-user.prod,user-ns,20,True,Pass1,Admin,QA,"
    "Lab,15/02/2026 11:00,15/02/2026 19:00,17/02/2026 11:00"
)


def _read(extra_headers="", extra_values=""):
    path = write_csv_tempfile(f"{HEADERS}{extra_headers}\n{VALUES}{extra_values}\n")
    try:
        schedules = read_csv_input(path)
    finally:
        os.unlink(path)
    assert len(schedules) == 1
    return schedules[0]


class TestCSVParsing:
    def test_canonical_columns(self):
        s = _read(
            ",Provision_Concurrency,Provision_Start_Interval",
            ",4,45",
        )
        assert s.concurrency == 4
        assert s.provision_start_interval == 45

    def test_legacy_concurrency_column_still_parses(self):
        s = _read(",Concurrency", ",7")
        assert s.concurrency == 7
        assert s.provision_start_interval is None

    def test_provision_concurrency_wins_over_legacy_column(self):
        s = _read(",Concurrency,Provision_Concurrency", ",7,4")
        assert s.concurrency == 4

    def test_start_delay_alias_parses(self):
        s = _read(",Start_Delay", ",90")
        assert s.provision_start_interval == 90

    def test_blank_interval_is_unspecified(self):
        s = _read(",Provision_Start_Interval", ",")
        assert s.provision_start_interval is None

    def test_non_positive_interval_is_ignored(self):
        s = _read(",Provision_Start_Interval", ",0")
        assert s.provision_start_interval is None


class TestWorkshopProvisionPayload:
    def _payload(self, **kwargs):
        config = make_config(dry_run=False)
        schedule = make_schedule(concurrency=2)
        rc_payload = build_resource_claim_payload(schedule, config)
        return build_workshop_provision_dict(
            "test-workshop",
            "user-ns",
            rc_payload,
            config,
            concurrency=schedule.concurrency,
            count=1,
            extra_parameters=None,
            fetch_catalog_defaults=False,
            **kwargs,
        )["spec"]

    def test_default_matches_flow_pacing(self):
        spec = self._payload()
        assert spec["startDelay"] == DEFAULT_PROVISION_START_INTERVAL == 30

    def test_explicit_interval_is_used(self):
        spec = self._payload(start_delay=45)
        assert spec["startDelay"] == 45

    def test_zero_and_negative_fall_back_to_default(self):
        assert self._payload(start_delay=0)["startDelay"] == DEFAULT_PROVISION_START_INTERVAL
        assert self._payload(start_delay=-5)["startDelay"] == DEFAULT_PROVISION_START_INTERVAL

    def test_concurrency_is_forwarded(self):
        assert self._payload()["concurrency"] == 2


# ---------------------------------------------------------------------------
# Multi-asset: the MultiWorkshop CRD has no per-asset knobs, so Flow patches the
# child WorkshopProvisions after the Babylon controller creates them.
# ---------------------------------------------------------------------------

import json
import subprocess
from unittest.mock import patch

from rhdp_flow import (
    _apply_multiworkshop_asset_provision_knobs,
    _parse_asset_value_map,
    create_multi_workshop_from_group,
)


class TestAssetValueMapParsing:
    def test_parses_pairs(self):
        assert _parse_asset_value_map("ci1=4, ci2=10") == {"ci1": 4, "ci2": 10}

    def test_empty_is_empty(self):
        assert _parse_asset_value_map("") == {}

    def test_skips_malformed_and_non_positive(self):
        assert _parse_asset_value_map("ci1=abc,ci2=0,ci3,=5,ci4=7") == {"ci4": 7}


class TestAssetColumnsInCsv:
    def test_asset_maps_parse_from_row(self):
        s = _read(
            ",Asset_Provision_Concurrency,Asset_Provision_Start_Interval",
            ',"ci1=4,ci2=2","ci1=45,ci2=10"',
        )
        assert s.asset_concurrencies == {"ci1": 4, "ci2": 2}
        assert s.asset_start_intervals == {"ci1": 45, "ci2": 10}


class TestAssetKnobPatch:
    def _run(self, provisions, **kwargs):
        patched = []

        def dispatcher(cmd, **kw):
            if "get" in cmd and "workshopprovision" in cmd:
                items = [
                    {
                        "metadata": {
                            "name": name,
                            "labels": {"babylon.gpte.redhat.com/asset-key": key},
                        }
                    }
                    for key, name in provisions.items()
                ]
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"items": items}), stderr="")
            if "patch" in cmd:
                patched.append((cmd[3], json.loads(cmd[cmd.index("-p") + 1])))
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        config = make_config(dry_run=False)
        config.multi_asset_knob_wait = 1
        with patch("rhdp_flow.subprocess.run", side_effect=dispatcher):
            _apply_multiworkshop_asset_provision_knobs(
                "mw-1",
                "user-ns",
                asset_concurrencies={"ci1": 4},
                asset_start_intervals={"ci1": 45, "ci2": 10},
                config=config,
            )
        return patched

    def test_patches_only_supplied_knobs(self):
        patched = self._run({"ci1": "wp-ci1", "ci2": "wp-ci2"})
        assert patched[0][0] == "wp-ci1"
        assert patched[0][1] == {"spec": {"concurrency": 4, "startDelay": 45}}
        assert patched[1][0] == "wp-ci2"
        assert patched[1][1] == {"spec": {"startDelay": 10}}

    def test_no_values_is_noop(self):
        config = make_config(dry_run=False)
        config.multi_asset_knob_wait = 1
        with patch("rhdp_flow.subprocess.run") as mock_run:
            _apply_multiworkshop_asset_provision_knobs(
                "mw-1",
                "user-ns",
                asset_concurrencies={},
                asset_start_intervals=None,
                config=config,
            )
        mock_run.assert_not_called()

    def test_missing_provision_is_skipped(self):
        patched = self._run({"ci1": "wp-ci1"})
        assert [p[0] for p in patched] == ["wp-ci1"]

    def test_dry_run_does_not_patch(self):
        config = make_config(dry_run=True)
        with patch("rhdp_flow.subprocess.run") as mock_run:
            _apply_multiworkshop_asset_provision_knobs(
                "mw-1",
                "user-ns",
                asset_concurrencies={"ci1": 4},
                asset_start_intervals=None,
                config=config,
            )
        mock_run.assert_not_called()


class TestGroupedMultiAssetForwarding:
    @patch("rhdp_flow.subprocess.run")
    def test_grouped_rows_pass_asset_maps_to_multiworkshop(self, mock_run):
        """Grouped rows with per-row intervals end up on the MultiWorkshop patch."""
        from tests.conftest import make_oc_dispatcher

        patched_bodies = []

        def dispatcher(cmd, **kwargs):
            if "get" in cmd and "workshopprovision" in cmd:
                items = [
                    {
                        "metadata": {
                            "name": f"wp-{ci}",
                            "labels": {"babylon.gpte.redhat.com/asset-key": ci},
                        }
                    }
                    for ci in ("ci1.prod", "ci2.event")
                ]
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"items": items}), stderr="")
            if "patch" in cmd:
                patched_bodies.append((cmd[3], json.loads(cmd[cmd.index("-p") + 1])))
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
            return make_oc_dispatcher()(cmd, **kwargs)

        mock_run.side_effect = dispatcher
        config = make_config(dry_run=False)
        sched1 = make_schedule(ci="ci1.prod", concurrency=2, provision_start_interval=45,
                               multi_workshop_name="group-knobs-test")
        sched2 = make_schedule(ci="ci2.event", concurrency=5, provision_start_interval=90,
                               multi_workshop_name="group-knobs-test")

        create_multi_workshop_from_group([sched1, sched2], config)

        assert ("wp-ci1.prod", {"spec": {"concurrency": 2, "startDelay": 45}}) in patched_bodies
        assert ("wp-ci2.event", {"spec": {"concurrency": 5, "startDelay": 90}}) in patched_bodies
