# Week 7, Day 2 — Searching, Big-O and the cost of finding things

**Session target:** 90 minutes  
**Goal:** Use algorithmic complexity to explain why search strategies behave differently as data grows.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## Start with the operation, not the label

Suppose RepoExplorer has a Python list containing 10 repository objects. Finding one by `full_name` is easy: inspect each item until a match appears. In the worst case, you inspect all 10. With 1,000,000 repositories, the same strategy may require one million comparisons. The algorithm is still correct; its cost scales with input size.

**Big-O** describes how resource use grows as input size grows, ignoring constant factors and lower-order terms for large inputs. Linear search is O(n). Binary search on sorted, random-access data is O(log n). A dictionary lookup is expected O(1) on average under normal hash-table assumptions, not a mathematical guarantee that every lookup always takes constant time.

## Linear search

Linear search checks elements one by one. It works on unsorted data and is simple, but the number of comparisons grows with n. Best case can be one comparison; worst case is n. For tiny lists, this can be perfectly reasonable. Big-O is a tool for reasoning, not a command to replace every list with a complicated structure.

## Binary search

Binary search repeatedly halves a sorted search interval. If the target is smaller than the middle value, discard the upper half; if larger, discard the lower half. After k steps, the remaining interval is roughly n / 2^k. That gives logarithmic growth. The requirement is crucial: the data must be sorted according to the same ordering used by the search, and the structure must support efficient access to the middle element.

```python
def binary_search(values, target):
    low, high = 0, len(values) - 1
    while low <= high:
        mid = (low + high) // 2
        if values[mid] == target:
            return mid
        if values[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
```

## Data structures change operation costs

An array/list gives fast index access but searching by an arbitrary value is linear unless sorted and searched with binary search. Inserting into the middle of a contiguous array-like structure may require shifting elements. A linked list can insert after a known node cheaply but searching for that node is linear and random access is not cheap. A binary search tree can support efficient search when balanced, but an unbalanced tree can degrade to O(n). Self-balancing trees maintain height constraints to avoid that worst shape.

## Translate the idea to databases

A database index is a data structure maintained alongside table data to accelerate selected lookup patterns. It has a storage and write-maintenance cost. A query planner chooses an access strategy; the application developer should inspect the plan instead of assuming the index was used. You will build and inspect indexes tomorrow.

## Exercise

For each structure, state the likely cost of (a) access by numeric position, (b) search by value, and (c) insertion in the middle: Python list, singly linked list, balanced search tree, hash table. State assumptions. Then implement linear and binary search and count comparisons for n = 16, 1,024 and 65,536.

**Checkpoint:** explain why binary search cannot simply be applied to an unsorted list, and why a binary search tree is not automatically O(log n).

## Assigned lecture and learning resources

- [Big-O notation — VisuAlgo](https://visualgo.net/en/sorting) — Interactive algorithm visualisation for comparing growth and operations.
- [OpenDSA — Searching](https://opendsa.cs.vt.edu/OpenDSA/Books/nyu/csci-ua102/spring-2021/section_5/html/SearchIntro.html) — Linear and binary search explanations and visualisations.
- [OpenDSA — Binary Search Trees](https://opendsa.cs.vt.edu/OpenDSA/Books/Catalog/html/BST.html) — Tree search and shape-dependent performance.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — benchmark lookup strategies

Use one generated dataset and compare three ways to find a repository by `full_name`.

1. Linear search through a list.
2. Dictionary lookup using `full_name` as the key.
3. Database lookup using a SQL query.

Run the comparison at 100, 10,000 and 100,000 records. Measure build time separately from lookup time. Test both successful and unsuccessful lookups. Keep the same target values across strategies.

Then answer:
- Why can a dictionary be faster for repeated in-memory lookups but require extra memory?
- Why does a database lookup have overhead even when an index exists?
- Why is binary search only valid when the data is sorted under the same comparison rule?
- Why should benchmark results include data size and repeated trials?

**Deliverable:** benchmark script, results table and a short interpretation. Add a test that checks all three strategies return the same result.
