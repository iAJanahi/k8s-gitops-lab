# Concepts

The terms and ideas that this repo uses, in the order of the build steps.
Several tables compare Kubernetes with AWS ECS, because ECS is a common starting point.

## 1. The main idea

Kubernetes cannot see inside an app. It only knows what the app tells it through HTTP endpoints.
The app in this repo exposes three endpoints for the platform.

![The contract between the app and the platform](diagrams/app-platform-contract.svg)

| Endpoint | Caller | Question it answers | Result of a failure |
|---|---|---|---|
| `/healthz` | kubelet | Is the process alive? | The container restarts. |
| `/readyz` | kubelet | Can the app accept traffic now? | The Pod gets no traffic. No restart. |
| `/metrics` | Prometheus | What did the app do? | A gap in the data. |

## 2. Kubernetes, compared with ECS

Kubernetes is an orchestrator. You declare the state that you want, and Kubernetes continuously makes the real state match it.

| ECS | Kubernetes | Note |
|---|---|---|
| Cluster | Cluster | Same idea. |
| Container instance (EC2) | Node | A machine that runs containers. |
| ECS agent | kubelet | The agent on each node. |
| Task | Pod | One or more containers that run together. The smallest unit. |
| Task definition | Pod template (inside a Deployment) | Image, ports, CPU, memory, environment. |
| Service (desired count, rolling update) | Deployment | Keeps N Pods alive and does rollouts. |
| Target group + Service Discovery | Service | A stable address in front of changing Pods. |
| ALB listener rules | Ingress | HTTP routing from outside. |
| Service auto scaling | HPA | Adds or removes Pods on CPU or other metrics. |
| ECS control plane | API server, scheduler, controllers, etcd | EKS runs these for you. kind runs them in Docker. |

A naming trap: an ECS "Service" is a Kubernetes **Deployment**. A Kubernetes "Service" is only the network address.

## 3. Definitions

| Term | Definition |
|---|---|
| Pod | The smallest unit that Kubernetes runs. One or more containers with one network address. |
| Deployment | An object that keeps a set number of identical Pods alive and replaces them step by step in a rollout. |
| Service | A stable address that sends traffic to the Pods that are ready. |
| Endpoints | The list of Pod addresses behind a Service. Only ready Pods are in the list. |
| Node | A machine that runs Pods. |
| kubelet | The agent on each node. It starts containers, runs the probes, and reports the results. |
| Manifest | A YAML file that describes one Kubernetes object. |
| Probe | An HTTP call that the kubelet makes on a timer to check a container. |
| HPA | Horizontal Pod Autoscaler. It changes the number of Pods based on a metric. |
| kind | "Kubernetes in Docker". A tool that runs a cluster on one machine, with containers as nodes. |
| Helm | A package manager for Kubernetes. It fills templates with values and sends the manifests to the cluster. |
| Chart | A folder of manifest templates with placeholders. |
| Values | The data that fills the placeholders in a chart. One file for each environment. |
| Release | One installation of a chart in a cluster. Each change to it gets a revision number. |
| IaC | Infrastructure as code. The infrastructure is described in files in Git, and a tool applies them. |
| GitOps | Git holds the desired state of the cluster. A tool in the cluster applies it and corrects drift. |
| ArgoCD | The GitOps tool in this repo. It compares Git with the cluster and syncs the difference. |
| Drift | A difference between the desired state in Git and the real state. |
| Counter | A metric that only increases. Example: total requests. |
| Histogram | A metric that counts values in buckets. Example: request duration. |
| Cardinality | The number of time series of a metric. Each new label value adds one. |
| Multi-stage build | A Dockerfile with several stages. Only the last stage becomes the image, so the build tools stay out of it. |

## 4. Liveness and readiness

| | Liveness (`/healthz`) | Readiness (`/readyz`) |
|---|---|---|
| Question | Is the process broken beyond repair? | Can it accept traffic now? |
| Cure on failure | The kubelet restarts the container. It is the same Pod. | The Pod is removed from the Service endpoints. No restart. |
| Typical cause | Deadlock, hung process | The app still starts, or a dependency is down |
| ECS equivalent | Container `healthCheck` in the task definition | ALB target group health check |
| Sign in `kubectl get pods` | The `RESTARTS` count increases | `READY` shows `0/1`, and the Pod is `Running` |

Rules:
- A dependency that is down must fail readiness, not liveness. A restart does not repair a database. If liveness fails, all Pods restart again and again (`CrashLoopBackOff`).
- Liveness must not depend on another system.
- The two probes are independent. A failed probe does not create a new Pod.

## 5. The image rules

| Rule | Reason |
|---|---|
| Multi-stage build | The build tools stay out of the final image. The image is smaller and has fewer packages for a scanner to flag. |
| Numeric non-root user (`USER 10001`) | A process that escapes a container has the rights of its user on the node. Kubernetes `runAsNonRoot` can verify a number, not a name. |
| Pinned dependency versions | The same build gives the same result tomorrow. |

## 6. Helm

Helm does not run containers and does not replace Kubernetes or EKS. It works on top of a cluster that exists.

- EKS, GKE, and kind answer the question "where does Kubernetes run?".
- Helm answers the question "how do I template, package, and version what I install into the cluster?".

The chain is: **chart + values → manifests → Kubernetes objects**.

| Job | ECS world | Kubernetes world |
|---|---|---|
| Runs the containers | ECS | Kubernetes (EKS, kind) |
| The finished definition | Task definition + service | Manifests (Deployment, Service, HPA) |
| Template with placeholders | `.tf` files, or a CloudFormation template | Helm chart |
| Values for each environment | `.tfvars`, or CloudFormation parameters | `values.yaml` |
| Fills in and sends | `terraform apply`, or a stack update | `helm upgrade` |

Helm has three version numbers:

| What | Where | It changes when |
|---|---|---|
| Chart version | `Chart.yaml`, `version` | The templates change. |
| App version | `Chart.yaml`, `appVersion` | The application image changes. |
| Release revision | Stored in the cluster by Helm | Each `helm install`, `helm upgrade`, or `helm rollback`. |

## 7. Two layers of "as code"

| Layer | What it describes | Tool | In this repo |
|---|---|---|---|
| Infrastructure | Network, subnets, security groups, the cluster itself | Terraform | VPC module, `terraform plan` only |
| Workloads | What runs inside the cluster | Helm charts, applied by ArgoCD | The app, ArgoCD, monitoring |

- Terraform runs when a person or a pipeline starts it. It compares the code with its state file.
- ArgoCD runs continuously inside the cluster. It compares Git with the live cluster and corrects drift.
- The workload layer needs a change after an infrastructure change only when a workload refers to an infrastructure object by name, ID, or address. Example: a new database endpoint goes into the Helm values.
- Terraform works with all clouds, but the code is not portable between them. The skill and the workflow (`plan`, then `apply`) move. The files do not.

Why code and not a console:

| Situation | With a console | With code |
|---|---|---|
| "Who changed this, and when?" | Search the audit log. | `git log`. |
| A wrong change | Nobody sees it before it happens. | A reviewer reads the pull request and the plan first. |
| The change broke something | You must remember the old values. | `git revert`. |
| The same setup in a new region | Hours of clicks. Small differences appear. | Run the same code. |
| The cluster is lost | Rebuild from memory. | Rebuild from Git. |

## 8. The release workflow

![A code fix goes from push to running Pods](diagrams/gitops-release.svg)

| # | Who acts | What happens | If it fails |
|---|---|---|---|
| 1 | Developer | Pushes the fix to GitHub. | |
| 2 | GitHub Actions | Runs the tests. | The pipeline stops. Nothing is built. |
| 3 | GitHub Actions | Builds the image. | |
| 4 | Trivy | Scans the image for known vulnerabilities. | The pipeline stops. The image is not pushed. |
| 5 | GitHub Actions | Pushes the image to the registry. | |
| 6 | Developer or pipeline | Changes `image.tag` in the chart values and commits. | |
| 7 | ArgoCD | Sees that Git and the cluster differ. It renders the chart and applies it. | |
| 8 | Deployment | Starts one new Pod. The old Pods keep serving. | |
| 9 | kubelet | Pulls the image, starts the container, and calls `/readyz`. | A wrong tag gives `ImagePullBackOff`. The old Pods keep serving. |
| 10 | Service | Adds the new Pod to its endpoints after `/readyz` returns 200. | The rollout stops. Users see no error. |
| 11 | Deployment | Removes one old Pod and repeats steps 8 to 10. | |
| 12 | Prometheus | Scrapes `/metrics` from the new Pods. | An alert fires if the error rate is high. |

- The only human actions are Git commits. Nobody runs `kubectl` or `helm` against the cluster.
- Rollback is `git revert` of the tag commit.
- The pipeline holds no cluster credentials, because ArgoCD pulls from inside the cluster.

## 9. Test levels

Each level catches faults that the level before it cannot see. Test each fault at the cheapest level that can catch it.

| Level | Question | Tool | Build step |
|---|---|---|---|
| Unit and API tests | Does the code return the right answers? | pytest + TestClient | 1 (done) |
| Container smoke test | Does the real image start and answer? | `docker run` + `curl` | 1 (by hand), 6 (automated) |
| Chart checks | Is the Helm chart valid? | `helm lint`, `helm template`, kubeconform | 2 |
| Cluster test | Does it run in Kubernetes with probes and scaling? | kind + `kubectl` | 3 |
| Load test | Does it scale under traffic? | k6 or hey | 3 (optional) |
| Lint and format | Is the code clean and consistent? | ruff | 6 |
| Coverage | Which lines did no test run? | pytest-cov | 6 |
| Dockerfile lint | Does the Dockerfile follow good practice? | hadolint | 6 |
| Image scan | Do the packages have known vulnerabilities? | Trivy | 6 |
| Infrastructure checks | Is the Terraform valid and safe? | `terraform validate`, `plan`, tflint, checkov | 7 |
