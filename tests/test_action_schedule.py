"""Regression tests for spec.actionSchedule stop handling.

The Babylon Workshop/WorkshopProvision CRDs type ``actionSchedule.stop`` as a
``date-time``; an empty string is rejected by the API server. A schedule with no
Auto_stop must therefore omit the key, not send ``"stop": ""``.
"""
import json
from unittest.mock import patch

from rhdp_flow import (
    RHDPConfig,
    WorkshopSchedule,
    build_resource_claim_payload,
    build_workshop_provision_dict,
    build_workshop_resource_dict,
    disable_autostop,
)


def make_schedule(auto_stop: str) -> WorkshopSchedule:
    return WorkshopSchedule(
        ci_name="Ansible Network Automation Lab",
        ci="zt-ansiblebu.ansible-network-automation-basics-lab-2.event",
        namespace="user-flow-autostop-test",
        enable_workshop_interface=True,
        password="test123",
        activity="Admin",
        purpose="QA",
        workshop_name="Ansible Network Automation Lab",
        provisioning_date="03/12/2026 10:00",
        auto_stop=auto_stop,
        auto_destroy="05/12/2026 10:00",
        is_cluster=False,
        is_tenant=False,
        detected_cluster_ci=None,
        detection_method=None,
    )


def test_workshop_omits_stop_when_no_auto_stop():
    config = RHDPConfig()
    payload = build_resource_claim_payload(make_schedule(""), config)

    # Provider parameterValues stay blank (no invented start+8h window)...
    assert payload["spec"]["provider"]["parameterValues"]["stop_timestamp"] == ""

    # ...but the Workshop spec must not carry an empty date-time.
    workshop = build_workshop_resource_dict(
        "test-workshop", "user-flow-autostop-test", payload, config, redirect=True
    )
    action_schedule = workshop["spec"]["actionSchedule"]
    assert "stop" not in action_schedule
    assert action_schedule["start"]


def test_workshop_includes_stop_when_auto_stop_set():
    config = RHDPConfig()
    payload = build_resource_claim_payload(make_schedule("04/12/2026 18:00"), config)
    workshop = build_workshop_resource_dict(
        "test-workshop", "user-flow-autostop-test", payload, config, redirect=True
    )
    assert workshop["spec"]["actionSchedule"]["stop"].startswith("2026-12-04T18:00")


def test_workshop_provision_omits_stop_when_no_auto_stop():
    config = RHDPConfig()
    payload = build_resource_claim_payload(make_schedule(""), config)
    provision = build_workshop_provision_dict(
        "test-workshop",
        "user-flow-autostop-test",
        payload,
        config,
        concurrency=1,
        count=1,
        extra_parameters=None,
        fetch_catalog_defaults=False,
    )
    action_schedule = provision["spec"]["actionSchedule"]
    assert "stop" not in action_schedule
    assert action_schedule["start"]


def test_workshop_provision_includes_stop_when_auto_stop_set():
    config = RHDPConfig()
    payload = build_resource_claim_payload(make_schedule("04/12/2026 18:00"), config)
    provision = build_workshop_provision_dict(
        "test-workshop",
        "user-flow-autostop-test",
        payload,
        config,
        concurrency=1,
        count=1,
        extra_parameters=None,
        fetch_catalog_defaults=False,
    )
    assert provision["spec"]["actionSchedule"]["stop"].startswith("2026-12-04T18:00")


_WORKSHOP_JSON = json.dumps({
    "items": [{
        "metadata": {"name": "test-workshop"},
        "spec": {"actionSchedule": {"start": "2026-12-03T10:00:00Z", "stop": "2026-12-04T18:00:00Z"}},
    }]
})
_PROVISION_JSON = json.dumps({
    "items": [{
        "metadata": {"name": "test-workshop"},
        "spec": {"actionSchedule": {"start": "2026-12-03T10:00:00Z", "stop": "2026-12-04T18:00:00Z"}},
    }]
})


@patch("rhdp_flow.subprocess.run")
def test_disable_autostop_removes_stop_with_json_patch(mock_run):
    """Clearing auto-stop must use a JSON-patch remove, never stop: ""."""
    responses = []

    def fake_run(cmd, **kwargs):
        responses.append(cmd)

        class R:
            returncode = 0
            stdout = ""
            stderr = ""

        r = R()
        if cmd[1] == "get" and cmd[2] == "workshop":
            r.stdout = _WORKSHOP_JSON
        elif cmd[1] == "get" and cmd[2] == "workshopprovision":
            r.stdout = _PROVISION_JSON
        return r

    mock_run.side_effect = fake_run

    config = RHDPConfig()
    patched = disable_autostop([make_schedule("04/12/2026 18:00")], config)

    assert patched == 2
    patch_cmds = [c for c in responses if "patch" in c]
    assert len(patch_cmds) == 2
    for cmd in patch_cmds:
        assert "--type" in cmd and cmd[cmd.index("--type") + 1] == "json"
        payload = json.loads(cmd[cmd.index("-p") + 1])
        assert payload == [{"op": "remove", "path": "/spec/actionSchedule/stop"}]
        assert '""' not in json.dumps(payload)
