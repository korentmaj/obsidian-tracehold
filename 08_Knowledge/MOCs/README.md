---
tags: [meta, moc]
---

# 🗺️ Maps of Content (MOCs)

> Example MOC index. Replace the clusters and projects below with your own.

MOC = "Map of Content" — a Zettelkasten concept. Each MOC links related notes into one cluster.

## Goal

Instead of every project living in isolation, we connect them by their **natural relationships** (which work together, which share stakeholders, which are technically similar).

## Active MOCs

| Cluster | Contents | Main projects |
|---------|----------|---------------|
| [[AI-Infra\|🔧 AI Infra]] | Cloud, agents, tooling | Infra-Project-A, Infra-Project-B |
| [[Active-Clients\|🤝 Active Clients]] | Active clients / operations | Acme-Website, Client-Onboarding |
| [[Products\|📦 Products]] | Own products / SaaS | Mobile-App, SaaS-Product |
| [[Exits\|💼 Exits]] | Sale transactions | Exit-Deal-A, Exit-Deal-B |
| [[Startup-Ideation\|🚀 Startup Ideation]] | New ventures | New-Venture-Idea |
| [[Content-Brand\|📣 Content & Brand]] | Social posts, content ideas | Content area + product promotion |

## When to use a MOC

- **Strategic overview** — "how do I stand with all my clients?" → open the Active-Clients MOC
- **Cross-pollination** — "can what I built for Client A be reused for Client B?" → the MOC shows the overlap
- **Resourcing** — "which agent scripts have I already built for AI infra?" → AI-Infra MOC

## Conventions

- MOC files live in `08_Knowledge/MOCs/`
- Each project has a `cluster:` field in its frontmatter that references a MOC
- Dataview queries pull thematically relevant conversations, ideas, and traces

## Dataview: all projects by cluster

```dataview
TABLE cluster as "Cluster", status, deadline
FROM "01_Projects"
WHERE file.name = "index"
SORT cluster ASC, status ASC
```
