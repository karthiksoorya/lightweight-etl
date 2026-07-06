from collections import defaultdict, deque


class CyclicDependencyError(Exception):
    def __init__(self, remaining_tables: list[str]):
        self.remaining_tables = remaining_tables
        super().__init__(
            "Cyclic or unresolved dependency detected among tables: "
            f"{', '.join(remaining_tables)}. Fix the relationships before running."
        )


def compute_load_order(tables: list[str], relationships: list[dict]) -> dict[str, int]:
    """Topologically sort `tables` given child->parent relationships.

    `relationships` items are shaped like {child_table, parent_table, ...} as produced
    by introspection.detect_relationships (or a manual relationship with the same shape).

    Returns {table_name: step_number}, step numbers starting at 1, parents before children.
    Raises CyclicDependencyError if the graph can't be fully ordered.
    """
    in_degree: dict[str, int] = {t: 0 for t in tables}
    children_of: dict[str, list[str]] = defaultdict(list)

    for rel in relationships:
        child, parent = rel["child_table"], rel["parent_table"]
        if child not in in_degree or parent not in in_degree:
            continue
        if child == parent:
            continue
        children_of[parent].append(child)
        in_degree[child] += 1

    # tables with no incoming edges (no parent among the selection) load first
    queue = deque(sorted(t for t, deg in in_degree.items() if deg == 0))
    order: list[str] = []

    while queue:
        # stable, deterministic ordering among tables at the same level
        batch = sorted(queue)
        queue.clear()
        for table in batch:
            order.append(table)
            for child in sorted(children_of[table]):
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)

    if len(order) != len(tables):
        remaining = [t for t in tables if t not in order]
        raise CyclicDependencyError(remaining)

    return {table: step + 1 for step, table in enumerate(order)}
