def borner_flowbox(flow, plafond: int):
    n, enfant = 0, flow.get_first_child()
    while enfant is not None:
        n += 1
        enfant = enfant.get_next_sibling()
    flow.set_max_children_per_line(max(1, flow.get_min_children_per_line(), min(n, plafond)))
    return flow
