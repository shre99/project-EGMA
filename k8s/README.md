# EGMA Kubernetes Deployment Guide

## 1. Prerequisites
- A running Kubernetes cluster (`minikube`, `kind`, `k3s`, or managed EKS/GKE/AKS) and `kubectl` configured.
- Container images pushed to `ghcr.io/shre99/project-egma-backend` and `ghcr.io/shre99/project-egma-frontend` (built automatically by `.github/workflows/ci-cd.yml`).
- For local `kind` images, use `kubectl apply -k k8s-local` (configured via `k8s-local/kustomization.yaml`).

## 2. Create Namespace and Secrets (Never Commit Real Secrets)
```bash
kubectl apply -f k8s/namespace.yaml

kubectl create secret generic egma-secrets -n egma \
  --from-literal=POSTGRES_DB=egma \
  --from-literal=POSTGRES_USER=egma_app \
  --from-literal=POSTGRES_PASSWORD='<strong-db-password>' \
  --from-literal=DATABASE_URL='postgresql+psycopg://egma_app:<url-encoded-password>@egma-postgres:5432/egma' \
  --from-literal=WHATSAPP_ACCESS_TOKEN='' \
  --from-literal=WHATSAPP_PHONE_NUMBER_ID='' \
  --from-literal=WHATSAPP_TEMPLATE_NAME=''
```

If your cluster uses private GHCR images, create an `imagePullSecret` and attach `imagePullSecrets` (or make the GHCR packages public / configure node credentials).

## 3. Deploy PostgreSQL, Run Migrations, and Start Workloads
```bash
kubectl apply -k k8s/
kubectl wait --for=condition=complete job/egma-db-migrate -n egma --timeout=120s
kubectl rollout status deployment/egma-backend -n egma
kubectl rollout status deployment/egma-frontend -n egma
```

## 4. Create Initial Admin & Seed Orders
```bash
BACKEND_POD=$(kubectl get pod -n egma -l app=egma-backend -o jsonpath='{.items[0].metadata.name}')
kubectl exec -it -n egma "$BACKEND_POD" -- python -m app.create_admin
kubectl exec -it -n egma "$BACKEND_POD" -- python -m app.seed_data --count 500
```

## 5. Access Locally via Port-Forward (or via Ingress)
```bash
kubectl port-forward -n egma svc/egma-frontend 3000:80
```
Open `http://localhost:3000` (Nginx proxies `/api` to `egma-backend:8000` automatically).

For production HTTPS Ingress:
1. Enable `tls` + `host` in `k8s/ingress.yaml`.
2. Set `COOKIE_SECURE: "true"`, `CORS_ORIGINS`, and `FRONTEND_LOGIN_URL` in `k8s/configmap.yaml`.

## 6. Backup and Restore PostgreSQL
```bash
# Backup to local disk (store an off-host copy too)
PG_POD=$(kubectl get pod -n egma -l app=egma-postgres -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n egma "$PG_POD" -- pg_dump -U egma_app -d egma -Fc > "backups/egma-k8s-$(date +%F-%H%M).dump"

# Restore test
kubectl exec -i -n egma "$PG_POD" -- pg_restore -U egma_app -d egma --clean --if-exists < backups/egma-k8s-latest.dump
```
