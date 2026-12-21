# Issue tracker: Local Markdown

Issues and specs live under `.scratch/`.

- One feature per directory: `.scratch/<feature-slug>/`.
- Specs: `spec.md` inside the feature directory.
- Tickets: `issues/<NN>-<slug>.md`, numbered from 01.
- Use one file per ticket.
- Record triage state in a `Status:` line using triage-labels.md.
- Append discussion under a `## Comments` heading.

“Publish to the issue tracker” means create the relevant Markdown file.
“Fetch a ticket” means read the referenced ticket file.

## Wayfinding

- Map: `.scratch/<effort>/map.md`.
- Decision tickets: `issues/<NN>-<slug>.md`.
- Record Type as research, prototype, grilling, or task.
- Record dependencies as `Blocked by: NN, NN`.
- Work open, unblocked, unclaimed tickets in numerical order.
- Mark a ticket claimed before working on it.
- On resolution, append an Answer section, mark it resolved,
  and link its findings from the map's Decisions so far section.
