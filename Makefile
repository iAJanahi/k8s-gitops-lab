SHELL := bash
.SHELLFLAGS := -o pipefail -c

CLUSTER := gitops-lab
CONTEXT := kind-$(CLUSTER)
IMAGE := ghcr.io/iajanahi/k8s-gitops-lab
TAG := 0.1.0
RELEASE := demo
METRICS_SERVER_VERSION := v0.9.1
METRICS_SERVER_URL := https://github.com/kubernetes-sigs/metrics-server/releases/download/$(METRICS_SERVER_VERSION)/components.yaml

.PHONY: test chart-check cluster-up image metrics-server deploy status cluster-down

test:
	app/.venv/bin/python -m pytest -q

chart-check:
	helm lint charts/app --strict
	helm template $(RELEASE) charts/app | kubeconform -strict -summary

cluster-up:
	kind create cluster --config kind/cluster.yaml

image:
	docker build -t $(IMAGE):$(TAG) app
	kind load docker-image $(IMAGE):$(TAG) --name $(CLUSTER)

metrics-server:
	kubectl --context $(CONTEXT) apply -f $(METRICS_SERVER_URL)
	kubectl --context $(CONTEXT) -n kube-system patch deployment metrics-server --type=json --patch-file kind/metrics-server-patch.json
	kubectl --context $(CONTEXT) -n kube-system rollout status deployment/metrics-server --timeout=120s

deploy:
	helm upgrade --install $(RELEASE) charts/app --kube-context $(CONTEXT) --wait --timeout 3m

status:
	kubectl --context $(CONTEXT) get deploy,rs,pods,svc,hpa

cluster-down:
	kind delete cluster --name $(CLUSTER)
