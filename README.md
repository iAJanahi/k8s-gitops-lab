# k8s-gitops-lab

A local Kubernetes GitOps platform: Terraform VPC module, kind, Helm, ArgoCD, Prometheus and Grafana, and a GitHub Actions pipeline with an image scan.

## Status
Work in progress. Started 2026-12-04.

## What this shows

## How to run

## Docs
- [Concepts](docs/concepts.md): definitions, comparison tables, and diagrams.
- [Issue log](docs/issues.md): each issue that appeared, its cause, and its fix.

## What broke and what I would do differently
The full list is in the [issue log](docs/issues.md).
- Image without the `USER` line: the container ran as `uid=0(root)` and could write to `/app`. With `USER 10001`, `id` shows `uid=10001` and the write fails with `Permission denied`. A Dockerfile runs as root unless it says otherwise.