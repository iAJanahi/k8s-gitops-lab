# Issue log

Each issue that appeared during the build, its cause, and its fix.
"On purpose" means that the failure was caused deliberately to learn from it.

## Fixed

| # | Step | Issue | How it was found | Cause | Fix | Lesson |
|---|---|---|---|---|---|---|
| 1 | 1 | The container ran as `uid=0(root)` and could write to `/app`. | On purpose: the image was built without the `USER` line. | A Dockerfile runs as root unless it says otherwise. | `RUN useradd --uid 10001 ...` and `USER 10001`. `id` now shows `uid=10001`, and a write to `/app` gives `Permission denied`. | Use a numeric user. Kubernetes `runAsNonRoot` can verify a number, not a name. |
| 2 | 1 | Requests that ended in an unhandled error were missing from `http_requests_total`. | Code review. | The middleware recorded the metrics after `call_next`. An exception skipped those lines. | The metrics are recorded in a `finally` block, with status `500` when no response exists. A test with a failing route proves it. | The first tests covered only the paths that work. Test the failure path too. |
| 3 | 1 | A caller could create unlimited time series through the `method` label. | Code review, reproduced on a live server. | The `path` label had a limit (`unmatched`), but `method` took any value from the request. | Methods outside a fixed list are recorded as `OTHER`. | Each label value that a caller controls needs a limit. This is the high-cardinality problem. |
| 4 | 1 | An empty `STARTUP_DELAY_SECONDS` crashed the app at start. `inf` and `nan` kept `/readyz` at 503 forever. | Code review. | `os.getenv(name, default)` uses the default only when the variable is absent. An empty string is not absent. | `parse_startup_delay` treats an empty value as `0` and stops with a clear message for a value that is not a finite number. | A Helm template can render an empty string. Validate configuration at start and fail with a clear message. |
| 5 | 1 | `/readyz` returned 500, not 503, when the startup code did not run. | Code review. | The ready flag was created only inside the startup code. | The flag is set to `False` directly after the app is created. | "Not ready" must be the default state. |
| 6 | 1 | The line that set the ready flag to false at shutdown had no effect. | Code review. | uvicorn closes its sockets before it runs the shutdown code, so no request can see the flag. | The line is removed. The real fix is a `preStop` sleep in the Helm chart (step 2). | Code that looks like it handles a problem, but does not, is worse than no code. |
| 7 | 1 | `pytest` failed from the repo root and worked only from `app/`. | Code review. | The pytest config was in `app/`, and pytest reads it only when it starts there. | `pytest.ini` is now in the repo root with `pythonpath = app`. Both folders work. | Run each command from the folder that CI uses. |
| 8 | 0 | Git gave the warning "LF will be replaced by CRLF". | First commit on Windows. | Git on Windows converts line endings by default. Shell scripts and Dockerfiles need LF. | `.gitattributes` with `* text=auto eol=lf`. | Set the line-ending rule in the repo, not on each machine. |
| 9 | 0 | A terminal could not find `gh` directly after its installation. | `gh` gave "command not found". | A program reads the PATH once, at its start. | Open a new terminal. | After an installation, start a new shell. |

## Open

| # | Step | Issue | Plan |
|---|---|---|---|
| 10 | 1 | A request with no response (the client disconnects, or a forced shutdown) is counted as status `500`. This is not proven by a test yet. | Reproduce the disconnect case first. Then count `500` only for a real exception, and use a separate label for cancelled requests. |
| 11 | 1 | The test client prints a deprecation warning: it wants `httpx2` in place of `httpx`. | Replace the package in `requirements-dev.txt` when the CI pipeline is built (step 6). |
| 12 | 1 | `pip` is still in the final image, because it is part of the copied virtual environment. | Remove it in the runtime stage as a hardening step. |
