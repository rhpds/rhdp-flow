"""Pydantic request/response schemas for the RHDP-Flow API."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------------------
# Mirror of rhdp_flow dataclasses
# ---------------------------------------------------------------------------

class WorkshopScheduleResponse(BaseModel):
    """Mirrors rhdp_flow.WorkshopSchedule."""

    ci_name: str
    ci: str
    namespace: str
    enable_workshop_interface: bool
    password: str
    activity: str
    purpose: str
    workshop_name: str
    provisioning_date: str
    auto_stop: str
    auto_destroy: str
    session_date: str = ""
    session_start: str = ""
    event_id: str = ""
    is_multi_asset: bool = False
    asset_cis: str = ""
    multi_workshop_name: str = ""
    users: int | None = None
    instances: int | None = None
    concurrency: int | None = None
    provision_start_interval: int | None = None
    salesforce_ids: str = ""
    salesforce_type: str = "opportunity"
    aws_regions: str = ""
    count: int | None = None
    white_glove: bool = True
    redirect: bool = True
    catalog_namespace: str = ""
    showroom_repo: str = ""
    showroom_ref: str = ""
    showroom_novnc: bool = False
    showroom_zerotouch: bool = False
    item_type: str | None = None
    cluster_ci_override: str | None = None
    is_cluster: bool = False
    is_tenant: bool = False
    detected_cluster_ci: str | None = None
    detection_method: str = "none"
    cluster_ci_source: str | None = None
    auto_added: bool = False


class CatalogItemParameter(BaseModel):
    """Summary of a single parameter from a CatalogItem spec (openAPIV3Schema)."""

    name: str
    type: str | None = None
    default: object | None = None
    minimum: object | None = None
    maximum: object | None = None
    enum: list[object] | None = None
    description: str | None = None


class CatalogItemEntry(BaseModel):
    """One row from cluster CatalogItem list (prod + event namespaces)."""

    id: str = Field(description="Catalog Item ID, e.g. openshift-cnv.ocp-virt-roadshow-multi-user.prod")
    display_name: str = Field(description="babylon.gpte.redhat.com/catalogItemDisplayName or id")
    catalog_namespace: str = Field(description="Kubernetes namespace listing was read from")
    description: str = Field("", description="babylon.gpte.redhat.com/description annotation")
    category: str = Field("", description="babylon.gpte.redhat.com/category annotation")
    parameters: list[CatalogItemParameter] = Field(default_factory=list, description="Parameter definitions from spec")


class DeploymentResultResponse(BaseModel):
    """Mirrors rhdp_flow.DeploymentResult."""

    ci_name: str
    ci: str
    namespace: str
    guid: str
    url: str
    status: str
    provisioning_date: str
    auto_stop: str
    auto_destroy: str
    timestamp: str
    error_message: str = ""
    showroom_url: str = ""
    showroom_status: str = ""
    password: str = ""
    cluster_name: str = ""
    cluster_capacity: str = ""
    users: int | None = None
    instances: int | None = None


# ---------------------------------------------------------------------------
# Request bodies
# ---------------------------------------------------------------------------

class DeployRequest(BaseModel):
    """Body for POST /api/deploy and /api/deploy/dry-run."""

    ci_filter: str | None = Field(
        None, description="Optional Catalog Item ID to filter (process only this CI)"
    )
    target_cluster: str | None = Field(
        None,
        description=(
            "Optional deploy-target cluster key (e.g. 'events'). "
            "UI defaults to 'events' (us-west-2) when configured; omit or empty uses this app's in-cluster ServiceAccount."
        ),
    )
    dry_run: bool = Field(False, description="Override global dry-run toggle")
    resource_lock: bool = Field(True, description="Apply lock-enabled label")
    enable_resource_pools: bool = Field(False, description="Enable Poolboy resource pools")
    white_glove: bool = Field(True, description="White-glove mode")
    redirect: bool = Field(True, description="Enable workshop UI redirect (labUserInterface.redirect)")
    showroom_novnc: bool = Field(False, description="Enable noVNC remote desktop in Showroom")
    showroom_zerotouch: bool = Field(False, description="Use zerotouch Showroom chart with setup/runtime automation")
    deploy_delay_seconds: float | None = Field(
        None,
        ge=0,
        le=60,
        description=(
            "Pause between workshops during serial deploy (concurrency=1). "
            "Omit for auto pace: 0s (<10), 0.5s (10–24), 1s (25+)."
        ),
    )
    deploy_concurrency: int | None = Field(
        None,
        ge=1,
        le=20,
        description=(
            "Max parallel workshop creates during deploy. "
            "Omit for default 5 (or RHDP_DEPLOY_CONCURRENCY)."
        ),
    )
    export_yaml_dir: str | None = Field(
        None,
        description="If set on dry-run deploy, write ResourceClaim / Workshop / WorkshopProvision YAMLs to this directory on the API host",
    )


class LockRequest(BaseModel):
    """Body for POST /api/operations/lock."""

    ci_filter: str | None = None


class ExtendRequest(BaseModel):
    """Body for POST /api/operations/extend-stop and extend-destroy."""

    days: int = Field(0, ge=0, le=30)
    hours: int = Field(0, ge=0, le=720)
    ci_filter: str | None = None


class DisableAutostopRequest(BaseModel):
    """Body for POST /api/operations/disable-autostop."""

    ci_filter: str | None = None


class ShowroomCleanupRequest(BaseModel):
    """Body for POST /api/operations/showroom-cleanup."""

    ci_filter: str | None = None


class ShowroomHealthRequest(BaseModel):
    """Body for POST /api/operations/showroom-health."""

    ci_filter: str | None = None


class ShowroomPreflightRequest(BaseModel):
    """Body for POST /api/operations/showroom-preflight (Demolition browser check)."""

    ci_filter: str | None = None


class ShowroomAppSetRequest(BaseModel):
    """Body for POST /api/operations/showroom-applicationset."""

    ci_filter: str | None = None
    seat_count: int | None = Field(None, ge=1, le=500)


class ScaleRequest(BaseModel):
    """Body for POST /api/operations/scale."""

    target_count: int = Field(..., ge=0, le=1000)
    ci_filter: str | None = None


class RetryRequest(BaseModel):
    """Body for POST /api/deploy/retry — re-deploy specific CI names."""

    ci_names: list[str] = Field(..., min_length=1, description="List of CI names to retry")
    dry_run: bool = Field(False, description="Run in dry-run mode")
    resource_lock: bool = Field(True, description="Apply lock-enabled label")
    enable_resource_pools: bool = Field(False, description="Enable Poolboy resource pools")
    white_glove: bool = Field(True, description="White-glove mode")
    redirect: bool = Field(True, description="Enable workshop UI redirect")
    deploy_delay_seconds: float | None = Field(
        None,
        ge=0,
        le=60,
        description="Pause between workshops when concurrency=1. Omit for auto pace.",
    )
    deploy_concurrency: int | None = Field(
        None,
        ge=1,
        le=20,
        description="Max parallel workshop creates. Omit for default 5.",
    )


class ResultRef(BaseModel):
    """Identifies a single deployment result row by (ci, namespace) — the key the
    dashboard stores results under (unique per row)."""

    ci: str = Field(..., description="Catalog Item identifier (the CI column)")
    namespace: str = Field(..., description="OpenShift namespace of the deployment")


class DeleteResultsRequest(BaseModel):
    """Body for POST /api/deploy/results/delete — remove result rows from the
    dashboard view. Does NOT undeploy anything on the cluster."""

    items: list[ResultRef] = Field(..., min_length=1, description="Result rows to delete")


class QAType(str, Enum):
    """Operator-facing QA order: catalog → setup → deploy+Soundcheck."""
    qa1 = "1"      # Verify catalog items exist
    qa2 = "2"      # Verify setup (schedule vs cluster)
    qa3 = "3"      # Verify deployment + Soundcheck
    both = "both"  # Setup + deployment (2+3)
    all = "all"    # Catalog + setup + deployment (1+2+3)


class QARequest(BaseModel):
    type: QAType = QAType.all
    namespace: str | None = Field(
        None,
        min_length=1,
        description="Optional namespace override for QA runs (can be comma-separated list); defaults to the loaded schedule namespace",
    )
    namespaces: list[str] | None = Field(
        None,
        description="Optional list of namespaces to scan for faster targeted QA",
    )
    event_id: str | int | None = Field(
        None,
        description=(
            "Labagator event id — scopes QA to schedules/workshops labeled "
            "labagator.redhat.com/event-id. Prefer this over namespace lists from Ops."
        ),
    )
    session_date: str | None = Field(
        None,
        description=(
            "Optional YYYY-MM-DD Ops floor day (labagator.redhat.com/session-date). "
            "When set, implies floor=day for that day without requiring a Babylon namespace."
        ),
    )
    session_start: str | None = Field(
        None,
        description=(
            "Optional session start (HH:MM or HHMM UTC) for future session-scoped runs "
            "(labagator.redhat.com/session-start)."
        ),
    )
    floor: Literal["day", "event"] = Field(
        "event",
        description="Ops Floor scope: day = one floor day (Catalog→Setup→Healthy); event = full schedule",
    )
    floor_date: str | None = Field(
        None,
        description="YYYY-MM-DD Ops Floor day pin when floor=day (matches Labagator floor_date)",
    )
    time_band: Literal["morning", "midday", "afternoon"] | None = Field(
        None,
        description="Optional Morning / Mid-day / Afternoon band within the floor day",
    )
    ci_names: list[str] | None = Field(
        None,
        description=(
            "Optional CI Name subset within the floor/namespace scope. "
            "Used to QA only early-deployed workshops or to retry failed rows; "
            "when set, new results merge into the previous QA result set."
        ),
    )

    @field_validator("namespace")
    @classmethod
    def _strip_namespace(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("event_id", mode="before")
    @classmethod
    def _normalize_event_id(cls, value: str | int | None) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @field_validator("session_start")
    @classmethod
    def _normalize_session_start(cls, value: str | None) -> str | None:
        if value is None:
            return None
        raw = str(value).strip()
        if not raw:
            return None
        digits = "".join(ch for ch in raw if ch.isdigit())
        if len(digits) >= 4:
            return digits[:4]
        if ":" in raw:
            parts = raw.split(":")
            try:
                return f"{int(parts[0]):02d}{int(parts[1]):02d}"
            except (ValueError, IndexError):
                return raw
        return raw

    @field_validator("ci_names")
    @classmethod
    def _normalize_ci_names(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [str(n).strip() for n in value if str(n).strip()]
        # Preserve order, drop dupes
        return list(dict.fromkeys(cleaned)) or None

    @field_validator("floor_date", "session_date")
    @classmethod
    def _normalize_floor_date(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        raw = value[:10]
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
            try:
                return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        raise ValueError("floor_date/session_date must be YYYY-MM-DD")


class DestroyCheckRequest(BaseModel):
    namespace: str | None = Field(
        None,
        min_length=1,
        description="Optional namespace override for destroy checks; defaults to the loaded schedule namespace",
    )

    @field_validator("namespace")
    @classmethod
    def _strip_namespace(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


# ---------------------------------------------------------------------------
# Job tracking
# ---------------------------------------------------------------------------

class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    paused = "paused"


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: int = Field(0, ge=0, le=100)
    message: str = ""
    results: list[DeploymentResultResponse] | None = None
    error: str | None = None
    log_file: str | None = None
    workspace_id: str | None = None


class WorkshopStateResponse(BaseModel):
    """Live Workshop CR state fetched from the Babylon cluster."""

    found: bool
    phase: str | None = None
    ordered: int | None = None
    lifespan_end: str | None = None
    stop_date: str | None = None


# ---------------------------------------------------------------------------
# Generic
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    detail: str
    status_code: int = 500


class HealthResponse(BaseModel):
    status: str
    oc_installed: bool = False
    oc_connected: bool = False
    cluster_url: str = ""
    user: str = ""
    message: str = ""
    base_domain: str = ""
    rhdp_api_reachable: bool = False
    # Babylon Admin Ops deep-link (standalone / outside Labagator)
    admin_ops_url: str = ""
    # Path inside Labagator for the embedded Babylon Admin Ops pane
    labagator_babylon_path: str = "/babylon"
    # Showroom Soundcheck base URL (QA3 enrich + Admin Ops)
    soundcheck_url: str = ""


class UploadResponse(BaseModel):
    count: int
    total_rows: int = 0
    skipped_rows: int = 0
    schedules: list[WorkshopScheduleResponse]


class LabagatorEventSummary(BaseModel):
    """Summary of a single event from Labagator's events API."""

    id: int
    name: str
    start_date: str
    end_date: str
    location: str = ""


class LabagatorEventsResponse(BaseModel):
    """Response for GET /api/labagator/events."""

    events: list[LabagatorEventSummary]
    error: str | None = None


class LabagatorSessionSummary(BaseModel):
    """One selectable room session from a Labagator event's deploy handoff."""

    room_session_id: int
    date: str = ""
    title: str = ""
    ci_name: str = ""
    deploy_on: str = ""
    users: str = ""
    item_type: str = ""


class LabagatorSessionsResponse(BaseModel):
    """Response for GET /api/schedules/labagator-sessions."""

    event_id: int
    event_name: str = ""
    sessions: list[LabagatorSessionSummary]
    error: str | None = None


class LabagatorPreviewResponse(BaseModel):
    """Response for GET /api/schedules/labagator-preview."""

    event_name: str
    session_count: int
    csv_text: str


class LabagatorImportRequest(BaseModel):
    """Body for POST /api/schedules/import-from-labagator."""

    csv_text: str
    filename: str = "labagator-import.csv"


class OperationResponse(BaseModel):
    success: bool
    message: str
    details: list[str] = Field(default_factory=list)


class DiffEntry(BaseModel):
    ci_name: str
    ci: str
    namespace: str
    change: Literal["added", "removed", "changed"]
    details: str = ""


class DiffResponse(BaseModel):
    added: list[DiffEntry]
    removed: list[DiffEntry]
    changed: list[DiffEntry]
    unchanged: int


class NumUsersViolation(BaseModel):
    """A single num_users limit violation."""

    ci_name: str
    ci: str
    namespace: str
    requested_users: int
    maximum: int
    minimum: int | None = None
    default_value: int | None = None


class UsersNotInCatalogAdvisory(BaseModel):
    """Users > 0 but catalog item has no num_users (e.g. use Instances for WorkshopProvision count)."""

    ci_name: str
    ci: str
    namespace: str
    users: int
    enable_workshop_interface: bool
    instances: int | None = None
    severity: Literal["high", "medium"]
    message: str


class UsersBlankCatalogDefaultAdvisory(BaseModel):
    """Users blank/0 but catalog defines num_users — seats fall back to catalog default (non-blocking)."""

    ci_name: str
    ci: str
    namespace: str
    users: int | None = None
    enable_workshop_interface: bool
    instances: int | None = None
    catalog_default: int | None = None
    severity: Literal["medium"] = "medium"
    message: str


class NumUsersValidationResponse(BaseModel):
    """Response for POST /schedules/validate-num-users."""

    violations: list[NumUsersViolation] = Field(default_factory=list)
    users_not_in_catalog: list[UsersNotInCatalogAdvisory] = Field(
        default_factory=list,
        description="Schedules with Users set where the catalog item does not define num_users",
    )
    users_blank_catalog_default: list[UsersBlankCatalogDefaultAdvisory] = Field(
        default_factory=list,
        description="Schedules with Users blank where the catalog defines num_users (catalog default seats)",
    )
    checked: int = 0
    skipped: int = 0
    limits: dict = Field(default_factory=dict, description="Per-CI maximum map, e.g. {'ci-name': 40}")


class ParameterValidationViolation(BaseModel):
    """An operator-supplied parameter value that violates the catalog item schema."""

    ci_name: str
    ci: str
    namespace: str
    parameter: str
    value: str | None = None
    allowed: list[str] | None = None
    severity: Literal["high", "medium"] = "high"
    message: str


class ParameterValidationResponse(BaseModel):
    """Response for POST /schedules/validate-parameters."""

    violations: list[ParameterValidationViolation] = Field(
        default_factory=list,
        description="Hard blockers — value violates an enum, so the Babylon order will fail",
    )
    warnings: list[ParameterValidationViolation] = Field(
        default_factory=list,
        description="Advisory — value set for an unknown parameter, or required param without default",
    )
    checked: int = 0
    skipped: int = Field(
        0, description="Schedules whose catalog item schema could not be read (cluster unreachable)"
    )


class CatalogNamespaceMismatch(BaseModel):
    """A catalog item found in a different namespace than expected."""

    ci_name: str
    ci: str
    namespace: str
    expected_catalog_namespace: str
    found_catalog_namespace: str
    suggestion: str


class CatalogNotFoundItem(BaseModel):
    """CI not found under the exact schedule name."""

    ci_name: str
    ci: str
    namespace: str
    expected_catalog_namespace: str
    message: str
    # Only when exactly one env-suffixed alternate exists (.prod OR .event OR .dev).
    suggested_ci: str | None = None
    # All published ci.{event,prod,dev} names found (empty if none).
    suffix_options: list[str] = Field(default_factory=list)


class ProdNotEventAdvisory(BaseModel):
    """CI will deploy via .prod (or already is .prod) instead of .event.

    Non-blocking: deploy succeeds. Surfaces event-stage awareness for Summit-style runs.
    """

    ci_name: str
    ci: str
    namespace: str
    event_published: bool = Field(
        description="True when base.event also exists on the cluster"
    )
    message: str


class CatalogNamespaceValidationResponse(BaseModel):
    """Response for POST /schedules/validate-catalog-namespaces."""

    mismatches: list[CatalogNamespaceMismatch] = Field(default_factory=list)
    not_found: list[CatalogNotFoundItem] = Field(
        default_factory=list, description="CIs not found in any catalog namespace"
    )
    # Using .prod while .event is preferred for big events — never blocks deploy.
    prod_not_event: list[ProdNotEventAdvisory] = Field(default_factory=list)
    checked: int = 0
    skipped: int = 0


class ClusterTenantValidationError(BaseModel):
    """A cluster-tenant ordering validation error."""

    ci_name: str
    tenant_ci: str
    cluster_ci: str
    tenant_date: str
    cluster_date: str
    namespace: str
    message: str


class ClusterTenantValidationWarning(BaseModel):
    """A cluster-tenant validation warning."""

    ci_name: str
    tenant_ci: str
    namespace: str
    message: str


class ClusterTenantValidationResponse(BaseModel):
    """Response for POST /schedules/validate-cluster-tenant."""

    errors: list[ClusterTenantValidationError] = Field(default_factory=list)
    warnings: list[ClusterTenantValidationWarning] = Field(default_factory=list)
    tenants_checked: int = 0
    clusters_found: int = 0


class PoolCapacityWarning(BaseModel):
    """A pool capacity warning (approaching full)."""

    ci_name: str
    ci: str
    namespace: str
    pool_name: str
    pool_saturation_percent: int
    placement_capacity_percent: int
    message: str
    severity: Literal["warning", "critical"]


class PoolNotFoundWarning(BaseModel):
    """A tenant catalog item with no matching pool."""

    ci_name: str
    ci: str
    namespace: str
    base_ci: str
    message: str


class PoolCapacityValidationResponse(BaseModel):
    """Response for POST /schedules/validate-pool-capacity."""

    warnings: list[PoolCapacityWarning] = Field(default_factory=list)
    not_found: list[PoolNotFoundWarning] = Field(default_factory=list)
    tenant_items_checked: int = 0
    pools_queried: int = 0


class ResourceStatus(BaseModel):
    exists: bool
    status: str           # "not_found" | "active" | "overdue"
    lifespan_end: str | None = None
    count: int | None = None
    healthy: bool | None = None


class DestroyCheckResult(BaseModel):
    ci_name: str
    ci: str
    namespace: str
    scheduled_destroy: str
    scheduled_stop: str
    workshop: ResourceStatus
    workshop_provision: ResourceStatus
    resource_claim: ResourceStatus
    overall_status: str   # "destroyed" | "active" | "overdue" | "not_deployed"
    stop_status: str      # "stopped" | "pending" | "stop_overdue" | "n/a"


class DestroyCheckResponse(BaseModel):
    count: int
    results: list[DestroyCheckResult]


class QAResultItem(BaseModel):
    """Typed representation of a QA check result."""

    ci_name: str
    ci: str
    namespace: str
    scheduled: str = ""
    deployed: str = ""
    status: str = ""
    matches_schedule: str = ""
    issues: str = ""
    expected_users: int | None = None
    actual_count: int | None = None
    # QA2 multi-workshop rows use "assigned/total" strings; single workshops use ints.
    workshop_users_assigned: int | str | None = None
    total_seats: int | None = None
    provisioning_date: str = ""
    auto_stop: str = ""
    auto_destroy: str = ""
    resourceclaim_name: str = ""
    resourceclaims: list[str] = Field(default_factory=list)
    link_to_service: str = ""
    landing_page_url: str = ""
    healthy: bool | None = None
    ready: bool | None = None
    lock_status: bool | None = None
    actual_start: str = ""
    actual_stop: str = ""
    actual_destroy: str = ""
    showroom_status: str = ""
    showroom_url: str = ""
    # Which QA stage produced this row ("1", "2", "3", "both", "all") and when.
    # Results are keyed by (namespace, ci_name, qa_type) so running one stage no
    # longer wipes the results of another stage or another event.
    qa_type: str = ""
    run_at: str = ""

    model_config = {"extra": "allow"}

    @field_validator("total_seats", "expected_users", "actual_count", mode="before")
    @classmethod
    def _empty_str_to_none_int(cls, v):
        """SelfPacedLab QA historically emitted \"\" for unknown seat counts."""
        if v is None or v == "":
            return None
        if isinstance(v, bool):
            return int(v)
        if isinstance(v, int):
            return v
        if isinstance(v, float):
            return int(v)
        try:
            return int(str(v).strip())
        except ValueError:
            return None


class OperatorOverride(BaseModel):
    """Local Flow tweak an operator accepted (not Labagator master)."""

    action: str
    summary: str
    detail: str = ""
    affected_count: int = 0
    timestamp: str = ""
    source: str = "upload"  # upload | deploy | other


class OperatorOverrideCreate(BaseModel):
    action: str
    summary: str
    detail: str = ""
    affected_count: int = 0
    source: str = "upload"


class SessionSummary(BaseModel):
    session_id: str
    filename: str
    schedule_count: int
    result_count: int
    timestamp: str
    has_results: bool
    deploy_log_file: str | None = None
    qa_log_file: str | None = None
    override_count: int = 0


# ---------------------------------------------------------------------------
# Pool Lookup Models
# ---------------------------------------------------------------------------

class PoolInfo(BaseModel):
    """ResourcePool information for a catalog item."""

    pool_name: str
    min_available: int
    max_available: int | None = None
    ready: int = 0
    available: int = 0
    claimed: int = 0
    provisioning: int = 0
    lifespan_default: str = "N/A"
    lifespan_unclaimed: str = "N/A"
    lifespan_maximum: str = "N/A"
    provider_name: str
    exists: bool = True


class PoolLookupResponse(BaseModel):
    """Response for pool lookup by catalog item."""

    catalog_item: str
    pool: PoolInfo | None = None
    has_pool: bool = False


class FillMissingDatesRequest(BaseModel):
    """Request to fill missing dates in schedules."""
    provisioning_date: str
    auto_stop: str
    auto_destroy: str


class ClusterNeed(BaseModel):
    """Details about cluster capacity needs for a tenant type."""
    cluster_ci: str
    tenant_ci_example: str
    tenant_count: int
    capacity_per_cluster: int
    clusters_needed: int
    clusters_in_csv: int
    deficit: int
    pool_available: int | None = None


class ClusterNeedsResponse(BaseModel):
    """Response for GET /schedules/cluster-needs."""
    needs: list[ClusterNeed] = Field(default_factory=list)
    total_tenant_count: int = 0
    total_deficit: int = 0


class CreateTenantClusterPoolsRequest(BaseModel):
    """Request to generate (and optionally apply) TenantClusterPool CRDs."""
    cluster_cis: list[str]
    enabled: bool = False
    min_clusters: int = Field(0, ge=0)
    max_clusters: int = 3
    min_available_sandbox_placements: int = Field(0, ge=0)
    max_placements: int = Field(15, ge=1)
    environment_level: str = "integration"
    cloud: str = "cnv-dedicated-shared"
    apply_to_cluster: bool = False


class TenantClusterPoolResult(BaseModel):
    """Per-pool result from create-tenant-cluster-pools."""
    name: str
    success: bool
    action: str = "created"  # "created" | "enabled" | "already_active"
    output: str = ""
    error: str = ""
