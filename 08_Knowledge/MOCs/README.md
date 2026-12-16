---
tags: [meta, moc]
---

# 🗺️ Maps of Content (MOCs)

A MOC ("Map of Content") groups related projects into one cluster, so an agent working on one of them also sees
what the others already solved.

| Cluster | Contents | Projects |
|---------|----------|----------|
| [[Client-Work_CLAUDE\|Client Work]] | Example, replace it with your own | Acme-Website, Client-Onboarding |

## When to add one

- Two or more projects share people, tools or templates
- You keep telling agents the same thing in several projects

One project on its own does not need a MOC.

## Conventions

- File name: `08_Knowledge/MOCs/<Cluster>_CLAUDE.md`
- Each project names its cluster in the `cluster:` field of its `index.md`

## Dataview: all projects by cluster

```dataview
TABLE cluster as "Cluster", status, deadline
FROM "01_Projects"
WHERE file.name = "index"
SORT cluster ASC, status ASC
```
