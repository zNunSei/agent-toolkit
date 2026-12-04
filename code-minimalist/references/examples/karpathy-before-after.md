# Karpathy coding guidelines: before and after

Practical examples distilled from `multica-ai/andrej-karpathy-skills`.

## 1. Think before coding

Task: "Make the search endpoint faster."

- **Before (silent assumption):** Adds Redis caching, new database indexes, and async workers without asking which bottleneck matters.
- **After (explicit tradeoffs):** States the two main options (query latency vs. payload size), asks which metric is failing, or proposes measuring with a quick timing check first.

## 2. Simplicity first

Task: "Calculate a 10% discount for orders over 100."

- **Before (over-abstraction):**
  ```python
  class DiscountStrategy:
      def apply(self, total: float) -> float: ...

  class PercentageThresholdStrategy(DiscountStrategy):
      def __init__(self, threshold: float, rate: float): ...
  ```
- **After (minimum code):**
  ```python
  def apply_discount(total: float) -> float:
      return total * 0.9 if total > 100 else total
  ```

## 3. Surgical changes

Task: "Fix the off-by-one bug in `paginate()`."

- **Before (drive-by refactoring):** Fixes `paginate()`, reformats 40 lines in the same file, renames an unrelated helper, and deletes an old unused function.
- **After (surgical diff):** Changes only the boundary condition in `paginate()` and any import/variable made unused by that edit. Mentions pre-existing dead code in the reply instead of deleting it.

## 4. Goal-driven execution

Task: "Fix the flaky sort order."

- **Before (guess and edit):** Rewrites the comparator immediately without reproducing the failure.
- **After (test-first loop):**
  1. Write a test that reproduces the inconsistent ordering -> verify: fails before the fix.
  2. Fix the comparator with a stable key -> verify: test passes consistently.
