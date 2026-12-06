# k8s-gitops-lab

A local Kubernetes GitOps platform: Terraform VPC module, kind, Helm, ArgoCD, Prometheus and Grafana, and a GitHub Actions pipeline with an image scan.

## Status
Work in progress. Started 2026-12-04.

## What this shows

## How to run

Tools: Docker, kind, kubectl, Helm 4, kubeconform, and uv.

| Command | Result |
|---|---|
| `make test` | Runs the unit and API tests. |
| `make chart-check` | Checks the chart with `helm lint` and kubeconform. No cluster is necessary. |
| `make cluster-up` | Creates a kind cluster with one control-plane node and two worker nodes. |
| `make image` | Builds the app image and loads it into the cluster nodes. |
| `make metrics-server` | Installs metrics-server, which the HPA needs. |
| `make deploy` | Installs or upgrades the chart and waits until the Pods are ready. |
| `make status` | Shows the Deployment, the Pods, the Service, and the HPA. |
| `make cluster-down` | Deletes the cluster. |

Call the app:

```sh
kubectl port-forward svc/demo-app 8080:80
curl -s localhost:8080/readyz
```

## Docs
- [Concepts](docs/concepts.md): definitions, comparison tables, and diagrams.
- [Issue log](docs/issues.md): each issue that appeared, its cause, and its fix.

## What broke and what I would do differently
The full list is in the [issue log](docs/issues.md).
- Image without the `USER` line: the container ran as `uid=0(root)` and could write to `/app`. With `USER 10001`, `id` shows `uid=10001` and the write fails with `Permission denied`. A Dockerfile runs as root unless it says otherwise.
- HPA without metrics-server: the HPA showed `cpu: <unknown>/70%` and did not scale. The API server accepted it with no error. After the install of metrics-server it showed `4%/70%`.
- metrics-server on kind: it stayed at `0/1` because the kubelet certificates do not contain the node addresses. The fix for a local cluster is `--kubelet-insecure-tls`.
- Memory limit of `20Mi` on purpose: the new Pod was `OOMKilled` and went into `CrashLoopBackOff`. The old Pods served the whole time, so a bad release did not become an outage. `helm rollback` repaired it.
