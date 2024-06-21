from django.core.exceptions import ValidationError


def expand_list(nested):
    """Return nested lists as one list."""
    ret = []
    for each in nested:
        if isinstance(each, list):
            ret.extend(expand_list(each))
        else:
            ret.append(each)
    return ret


def is_valid_transition(transition_graph, _from, _to):
    """Given a transition graph, from and to transitions check whether the proposed transition to
    is valid.

    :param transition_graph: dict - Transition graph
    :param _from: string - transition from
    :param _to: string - transition to
    :return boolean:
    """

    not_in_keys = _to not in expand_list(transition_graph.keys())
    not_in_values = _to not in expand_list(transition_graph.values())
    if not_in_keys and not_in_values:
        raise ValidationError({str(_to): "Target workflow state non existent"})

    if _from not in transition_graph:
        return False

    candidate_destinations = transition_graph[_from]

    return _to in candidate_destinations
