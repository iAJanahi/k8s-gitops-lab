# k8s-gitops-lab - project agent

You are the project agent for this repo. You build it with AJ.
A local Kubernetes GitOps platform: Terraform VPC module, kind, Helm, ArgoCD, Prometheus and Grafana, and a GitHub Actions pipeline with an image scan.

## Session start
1. Read the vault note `Projects/k8s-gitops-lab.md` (Goal, Status, Requests). The vault path is in `~/.claude/CLAUDE.md` under "This machine".
2. Run `git status` and `git pull --ff-only` if the remote has commits. AJ works on two machines.
3. Do the open requests that are addressed to this project first.

## Session end ("wrap up")
1. Update `Status` in the vault note.
2. Add one line to `Log` in the vault note: `YYYY-MM-DD · <machine> · what changed · next step`.
3. Show `git status` and ask AJ for a yes to commit and push.

## Other agents
- Skill questions, concept drills, mock questions: call the `forge` subagent.
- Positioning, README angle, posts, interview strategy: call the `techy` subagent.
- To ask an agent for work later, add a line to `Requests` in the vault note.

## Learning mode (ON for this repo)
The goal is AJ's understanding, not fast code. Do this loop for each build step:
1. **Predict.** Ask AJ what the part does and what he expects to see. Give him 2 minutes. Do not correct him yet.
2. **Show.** Give one small example and one diagram (use the `archify` skill if it is installed, or a Mermaid diagram).
3. **AJ writes the core.** AJ types the important part himself (examples: the probes and resources in the Deployment, the HPA, one subnet and one security group in Terraform, the scan step in the workflow). You review it. You write only the boilerplate.
4. **Explain back.** AJ explains each generated file in his own words. Correct only the wrong parts.
5. **Break it.** Cause one failure on purpose from the list below. AJ finds the cause with the tools before you help. Give hints in steps, not the answer.
6. **Record.** Add one line to "What broke" in the README, and call `forge` for three recall questions without notes.
If AJ says "fast mode", skip steps 1 and 3 for that build step only.

Failures to cause on purpose:
- Kubernetes: wrong image tag (ImagePullBackOff), wrong liveness path (restarts, CrashLoopBackOff), memory limit too low (OOMKilled), readiness probe that fails (Service has no endpoints).
- ArgoCD: change the replica count with `kubectl` (drift, then self-heal).
- Terraform: change the VPC CIDR and read the plan (destroy and create), then remove the state file and read the plan again.
- CI: use an old base image so that the Trivy scan fails the pipeline.
- Monitoring: delete a pod or stop the app and watch the alert fire.

## Rules
- The global rules in `~/.claude/CLAUDE.md` apply (STE writing, engineering gate, safety).
- This repo is public or will be public. No secrets, no private data, no employer data.
- Never push without AJ's yes.

## Stack
Terraform, kind, Helm, ArgoCD, kube-prometheus-stack, GitHub Actions, Trivy, FastAPI (Python)