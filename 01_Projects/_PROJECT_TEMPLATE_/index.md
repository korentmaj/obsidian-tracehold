---
tags: [project]
status: active        # active | on-hold | done | dropped
created: 
deadline: 
owner: 
cluster: 
---

# Acme-Website

> Obsidian view for this project. The agent brief lives in `CLAUDE.md` (same folder).

## 🎯 Goal

What exactly do I want to achieve? (1-2 sentences, the end state)

## 💡 Why

Why does this matter? What happens if I don't do it?

## 📅 Due dates & milestones

- [ ] Milestone 1 — DATE
- [ ] Milestone 2 — DATE
- [ ] DONE — DATE

## ✅ Next steps

- [ ] 

## 🤖 Agent traces

```dataview
LIST FROM "05_Agents/Traces"
WHERE contains(file.outlinks, this.file.link)
SORT file.name DESC
```

## 🔗 Links

- Resources: 
- Meetings: 
- People: 

## 📝 Notes

```dataview
LIST FROM "01_Projects/Acme-Website/notes"
SORT file.mtime DESC
```
