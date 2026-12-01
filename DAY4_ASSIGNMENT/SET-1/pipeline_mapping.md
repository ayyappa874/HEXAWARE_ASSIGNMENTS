# Half-Page Pipeline Mapping – Definition of Done

| Pipeline stage | Required activity | Evidence / gate |
|---|---|---|
| Build | Compile application, resolve dependencies and run static analysis. | Build succeeds; no blocking static-analysis issues. |
| Test | Execute unit tests, integration tests and relevant regression tests. | All required tests pass; failures are fixed or explicitly handled. |
| Review | Peer review the code, test coverage, security-sensitive changes and acceptance criteria. | Reviewer approval and resolved review comments. |
| Merge | Merge the approved change through the protected branch workflow. | CI checks pass on the target branch; change is traceable to the story. |

**Flow:** Developer commit → automated build → automated tests → peer review → merge → deployable increment.

A pipeline is not a substitute for the Scrum team's Definition of Done. The team defines quality expectations, and every Increment must meet them before it is considered Done.
