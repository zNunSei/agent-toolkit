# Progressive Disclosure Search Protocol (`progressive-search.md`)

When querying persistent cross-session memory, agents must execute progressive disclosure to minimize token overhead:

```text
[Step 1: search] ──> [Step 2: timeline] ──> [Step 3: get_observations] ──> [Step 4: get_tool_uses]
   (50-100 tok)         (Chronology)            (500-1000 tok)                 (Raw I/O, >64KB)
```

## Step 1: Index Scan (`search`)
Search for relevant observations by keyword, project, or category:
```json
search({
  "query": "jwt authentication",
  "limit": 15,
  "project": "my-project",
  "obs_type": "bugfix,feature,decision"
})
```
Returns IDs, timestamps, categories, and concise titles.

## Step 2: Surrounding Context (`timeline`)
Examine the chronological sequence around a specific anchor ID:
```json
timeline({
  "anchor": 11131,
  "depth_before": 3,
  "depth_after": 3,
  "project": "my-project"
})
```
Reveals what happened immediately before and after the event.

## Step 3: Fetch Full Details (`get_observations`)
Fetch detailed records only for selected observation IDs:
```json
get_observations({
  "ids": [11131, 10942],
  "orderBy": "date_desc"
})
```
Returns architectural concepts, modified files, and narrative facts.

## Step 4: Raw Tool I/O (`get_tool_uses`)
Use this tool only when the exact literal terminal output, compiler error trace, or diff bytes are required.
```json
get_tool_uses({
  "ids": ["toolu_01..."],
  "project": "my-project"
})
```

## Durable Note-Taking (`save_memory`)
Persist important decisions or subtle bugfixes directly to the episodic memory engine:
```json
save_memory({
  "title": "Use KaTeX instead of MathJax in UI widgets",
  "text": "All math rendering in markdown widgets must use KaTeX with inline $ and display $$.",
  "project": "current-project"
})
```
