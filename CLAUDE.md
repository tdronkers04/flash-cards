## Purpose

I'm building this project primarily for my own learning. When writing code, call out important concepts and takeaways for the following general categories:

- Monorepos
- Nx
- Python
- FastAPI
- SQL/ SQLAlchemy
- CI
- Docker
- Progressive Web Apps (PWAs)
- Service Workers
- AI Agents in Production:
  - Evals
  - Monitoring

Save these "teaching moments" as markdown files in the `@/docs/learning` directory. Include a mini-quiz at the end of each.

## Code Comments

## Comments

Write comments sparingly: first try to make the code say it through better names, smaller functions, or tighter types, and keep a comment only for a "why" the code can't express, such as an external constraint or a dependency workaround. Never write comments that restate the code or narrate changes, and encode rules like "don't change this" or "keep in sync with X" as a type, test, or lint check instead of a comment. Fix lint and type suppressions rather than adding them, and when one is unavoidable, give a one-line reason.

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
