# Flow DR standby on ocpv-infra02

Dormant copy of `rhdp-flow` for Labagator/Flow DR. Scheduler replicas stay at **0** until cutover. Postgres receives hourly restores from `s3://labagator-backups/flow-prod/`.

See Labagator `docs/DR_CUTOVER.md` for the full cutover procedure.

## Apply

```bash
KC02=$HOME/secrets/ocpv-infra02.wdc07.infra.demo.redhat.com.kubeconfig
oc --kubeconfig=$KC02 apply -k openshift/overlays/infra02-dr/

# Create oauth cookie secret (not in git)
oc --kubeconfig=$KC02 -n rhdp-flow create secret generic rhdp-scheduler-oauth \
  --from-literal=cookie-secret="$(openssl rand -base64 32)" \
  --dry-run=client -o yaml | oc --kubeconfig=$KC02 apply -f -

# Set DB password + RHDP_DATABASE_URL (do not commit)
# Copy Feature 2 cluster-* secrets from infra01 only at cutover (or pre-stage unused).
```

## Standby restore secret

```bash
# Reuse labagator-s3-backup IAM keys (Get/List on labagator-backups)
oc --kubeconfig=$KC02 -n rhdp-flow create secret generic rhdp-flow-standby-restore \
  --from-literal=aws-access-key-id=... \
  --from-literal=aws-secret-access-key=... \
  --dry-run=client -o yaml | oc --kubeconfig=$KC02 apply -f -
```
