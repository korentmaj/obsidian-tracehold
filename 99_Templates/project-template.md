---
tags: [project]
status: active        # active | on-hold | done | dropped
created: {{date:YYYY-MM-DD}}
deadline: 
owner: 
---

# {{title}}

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
LIST FROM "01_Projects/{{title}}/notes"
SORT file.mtime DESC
```
