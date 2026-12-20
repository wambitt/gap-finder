# Search and discovery

- Search exists wherever lists can grow; debounced input; keyboard friendly
- Matching: case/diacritics-insensitive, typo tolerance, prefix, stemming, synonyms where useful
- Ranking and relevance tuning; recency or popularity signals
- Filters/facets, sort options, pagination; result counts; highlight matches
- "No results" state with suggestions; recent and popular searches; autocomplete
- Index kept in sync on create/update/delete; reindex tooling; consistent permissions (no leaking private items)
- Query safety: escaping, length limits, rate limiting, expensive-query protection
- Full-text engine or DB index chosen to match scale (LIKE '%x%' on big tables is a gap)
- Analytics on zero-result queries
- URL-addressable search state (shareable links)
