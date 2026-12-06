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
| Chart checks | Is the Helm chart valid? | `helm lint`, `helm template`, kubeconform | 2 (done) |
| Cluster test | Does it run in Kubernetes with probes and scaling? | kind + `kubectl` | 3 (done) |
| Load test | Does it scale under traffic? | k6 or hey | 3 (optional) |
| Lint and format | Is the code clean and consistent? | ruff | 6 |
| Coverage | Which lines did no test run? | pytest-cov | 6 |
| Dockerfile lint | Does the Dockerfile follow good practice? | hadolint | 6 |
| Image scan | Do the packages have known vulnerabilities? | Trivy | 6 |
| Infrastructure checks | Is the Terraform valid and safe? | `terraform validate`, `plan`, tflint, checkov | 7 |

## 10. The chart (`charts/app/`)

The chart creates three objects: a Deployment, a Service, and a HorizontalPodAutoscaler (HPA).

### Requests and limits

| | Request | Limit |
|---|---|---|
| Meaning | The amount that the Pod reserves. | The maximum that the container can use. |
| Who uses it | The scheduler, to select a node. The HPA, as the base for its percent. | The kubelet and the Linux kernel. |
| CPU above the number | Permitted when the node has free CPU. | The kernel slows the container (throttling). No restart. |
| Memory above the number | Permitted, but the Pod is a candidate for eviction when the node has no free memory. | The kernel stops the container (`OOMKilled`). The kubelet restarts it. |
| ECS equivalent | `memoryReservation` and `cpu` of the task | `memory` (hard limit) of the task |

The chart sets a CPU request, a memory request, and a memory limit. It sets no CPU limit. A CPU limit slows the app during short peaks, also when the node has free CPU. The CPU request already gives each Pod its fair share. Memory is different: a container cannot give memory back, so a limit protects the node.

### The HPA

- The CPU percent of the HPA is a percent of the CPU **request**, not of the limit and not of the node.
- Formula: `desired replicas = ceil(current replicas x current percent / target percent)`.
- Example: 2 Pods use 140m each. The request is 100m and the target is 70%. The result is `ceil(2 x 140 / 70) = 4` Pods.
- Without a CPU request, the HPA shows `<unknown>` and does not scale.
- The HPA reads CPU use from metrics-server. kind does not install metrics-server by default.
- ECS equivalent: target tracking on `ECSServiceAverageCPUUtilization`.

When the HPA is on, the Deployment template does not render `replicas`. Two owners of one field cause a conflict: each `helm upgrade` or ArgoCD sync would set the count back to the chart value, and the HPA would change it again.

### Clean drain with `preStop`

When a Pod is deleted, two actions start at the same time: the kubelet stops the container, and the Service removes the Pod from its endpoints. The removal takes a moment to reach each node. A request can arrive at a container that is already closed.

| Order | Action |
|---|---|
| 1 | The Pod is marked as terminating. The endpoint removal starts. |
| 2 | The `preStop` hook runs: sleep 5 seconds. The app still serves requests. |
| 3 | The kubelet sends `SIGTERM`. uvicorn completes the open requests and stops. |
| 4 | If the container still runs after `terminationGracePeriodSeconds` (30), the kubelet sends `SIGKILL`. |

The 30 seconds include the `preStop` time. ECS equivalent: the deregistration delay of the target group, and `stopTimeout` of the container.

### Security context

| Setting | Effect |
|---|---|
| `runAsNonRoot: true`, `runAsUser: 10001` | The kubelet refuses to start a container that runs as root. |
| `allowPrivilegeEscalation: false` | The process cannot get more rights than its parent. |
| `readOnlyRootFilesystem: true` | The container cannot write to its filesystem. An attacker cannot add a file. |
| `capabilities.drop: [ALL]` | The process has no special kernel rights. |
| `seccompProfile: RuntimeDefault` | The container runtime blocks dangerous system calls. |

### Other chart decisions

- The image tag is `.Chart.AppVersion` unless `image.tag` is set. One number gives the image tag, the `APP_VERSION` variable, and the version label.
- `STARTUP_DELAY_SECONDS` is rendered only when the value is set and is not `0`. An empty value never reaches the app.
- The selector labels (`name`, `instance`) do not contain the version. A Deployment selector cannot change after creation, so it must not contain a value that changes with each release.
- The probes use the port name `http`, not the number. The number is in one place only.

## 11. The cluster (`kind/`)

### kind and kubectl

kind runs real Kubernetes in Docker containers. Each node is one container. The API server, the scheduler, and the kubelet are the same software that runs on EKS. kind is for local work, tests, and CI, not for production.

`kubectl` is the command-line client of the Kubernetes API server. It reads, creates, changes, and deletes objects. The kubeconfig file holds a list of clusters, and the current context selects the cluster that gets the commands. Helm uses the same kubeconfig.

```mermaid
flowchart LR
  K["kubectl"] --> C["kubeconfig: current context"]
  H["helm"] --> C
  C -->|"context kind-gitops-lab"| A1["API server in kind"]
  C -.->|"other context"| A2["API server on EKS"]
```

### From the image to running Pods

```mermaid
flowchart LR
  B["1. docker build"] --> I["Image on the workstation"]
  I -->|"2. kind load docker-image"| N["Image in containerd on each node"]
  H["3. helm install"] -->|"Deployment, Service, HPA"| A["API server"]
  A --> S["Scheduler selects a worker"]
  S --> KL["kubelet on the worker"]
  KL -->|"image is local, no pull"| CT["containerd starts the container"]
  N -.-> CT
```

`kind load` is a local shortcut. In production the kubelet pulls the image from a registry. `pullPolicy: IfNotPresent` tells the kubelet to use the local copy.

### What the chart creates in the cluster

```mermaid
flowchart TB
  HPA["HPA: min 2, max 5, target 70% CPU"] -->|"sets the replica count"| D["Deployment"]
  D -->|"owns"| RS["ReplicaSet (name ends with the hash of the Pod template)"]
  RS --> P1["Pod on worker 1"]
  RS --> P2["Pod on worker 2"]
  U["Request"] --> SVC["Service: one stable address, port 80"]
  SVC --> ES["EndpointSlice: addresses of the ready Pods, port 8000"]
  ES --> P1
  ES --> P2
```

| Term | Definition |
|---|---|
| ReplicaSet | The object that keeps the Pod count. A Deployment creates one ReplicaSet for each version of the Pod template. |
| EndpointSlice | The list of Pod addresses behind a Service. Only ready Pods are in it. |
| DaemonSet | A workload that runs one Pod on each node. Examples: `kube-proxy` and the network plugin. |
| metrics-server | The part that reads CPU and memory use from the kubelet on each node and gives it to the HPA and to `kubectl top`. |
| Reconcile loop | A controller compares the wanted state with the real state, again and again, and corrects the difference. |

### Rolling update

| Idea | ECS | Kubernetes |
|---|---|---|
| The unit that runs | Task | Pod |
| The versioned template | Task definition revision | Pod template (its hash names the ReplicaSet) |
| Start states | `PROVISIONING`, `PENDING`, `RUNNING` | `Pending`, `ContainerCreating`, `Running` |
| Ready for traffic | The ALB target is healthy | The readiness probe passes |
| Extra capacity during the update | `maximumPercent` | `maxSurge` (default 25%, rounded up) |
| Minimum capacity during the update | `minimumHealthyPercent` | `maxUnavailable` (default 25%, rounded down) |
| Automatic rollback on a bad release | Deployment circuit breaker | Not built in. The rollout stops and waits for a tool or a person. |

With 2 replicas, the defaults give at most 1 extra Pod and never fewer than 2 ready Pods. The Deployment removes an old Pod only after a new Pod is ready. For this reason a release that cannot start does not cause an outage.

A rollback uses the old ReplicaSet again, because the same Pod template gives the same hash. Helm adds a new revision for a rollback. The history only grows.

### Two causes of a restart

| | Liveness failure | Out-of-memory kill |
|---|---|---|
| Who acts | The kubelet, after 3 failed checks | The Linux kernel, at once |
| Evidence in `kubectl describe pod` | The event `Liveness probe failed` | `Last State: Terminated`, `Reason: OOMKilled`, `Exit Code: 137` |

`CrashLoopBackOff` is not a cause. It says that the container stops again and again, and that the kubelet waits longer before each new start. The cause is in `Last State` and in the logs.

### Diagnosis order

| # | Command | Question |
|---|---|---|
| 1 | `kubectl get pods` | Which Pod is unhealthy, and what is its status? |
| 2 | `kubectl describe pod <name>` | Why? Read `State`, `Last State`, and `Events`. |
| 3 | `kubectl logs <name> --previous` | What did the app say before it stopped? |
| 4 | `kubectl rollout status deployment/<name>` | Is a rollout in progress or stopped? |
| 5 | `helm history <release>` and `helm get values <release>` | What changed in the release? |
