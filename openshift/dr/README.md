# Flow DR (S3 backup + infra02 standby)

| Artifact | Cluster | Purpose |
|----------|---------|---------|
| `flow-s3-backup.yaml` | ocpv-infra01 `rhdp-flow` | Hourly dump → `s3://labagator-backups/flow-prod/` |
| `flow-standby-restore.yaml` | ocpv-infra02 `rhdp-flow` | Hourly restore into standby Postgres |
| `../overlays/infra02-dr/` | ocpv-infra02 | Dormant Flow deploy (scheduler replicas 0) |

Labagator cutover procedure: `labagator-prod/docs/DR_CUTOVER.md`.

## One-time S3 prefix lifecycle

```bash
# 7-day expiry on flow-prod/ (same bucket as Labagator)
aws s3api put-bucket-lifecycle-configuration --bucket labagator-backups --lifecycle-configuration file://<(cat <<'EOF'
{
  "Rules": [
    {"ID":"expire-7d-prod","Prefix":"prod/","Status":"Enabled","Expiration":{"Days":7}},
    {"ID":"expire-7d-flow-prod","Prefix":"flow-prod/","Status":"Enabled","Expiration":{"Days":7}}
  ]
}
EOF
)
```

(Merge with any existing rules; do not wipe unrelated prefixes.)
