# Maintainability and architecture

## Structure
- Clear layering (routes/controllers → services → data access); business logic not buried in UI or handlers
- Consistent file/folder conventions; modules with single responsibilities
- Configuration centralized; constants instead of magic numbers/strings
- Interfaces/boundaries around third-party services so they can be swapped and mocked
- Shared types/schemas between layers (no drifting duplicated definitions)

## Code health
- Very large files/functions, deep nesting, high duplication; dead code
- Naming consistency; comments explaining why; no stale docs
- Error handling strategy consistent (one pattern, not five)
- Logging conventions; dependency injection or at least testable seams
- Type coverage (TypeScript strict, mypy, etc.); lint rules enforced

## Evolution
- Decision records for key choices; architecture diagram
- Migration/refactor plans for known debt; tracked TODOs with owners/issues
- Backward-compatibility strategy for public interfaces
- Bus factor: knowledge documented, not only in one head
- Dependency upgrade routine; deprecation tracking
