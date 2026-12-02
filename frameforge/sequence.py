"""Stable sequence edits over immutable references to original images."""

from collections import deque
from dataclasses import replace
from itertools import groupby
from uuid import uuid4

from .media import Segment, move_selection, sort_sources


def segment_ranges(sources):
    start = 0
    for segment, items in groupby(sources, key=lambda item: item.segment):
        end = start + sum(1 for _ in items)
        yield segment, start, end
        start = end


def selected_ranges(selection):
    for _, indices in groupby(enumerate(sorted(set(selection))), key=lambda pair: pair[1] - pair[0]):
        run = [index for _, index in indices]
        yield run[0], run[-1] + 1


def sort_queue(sources, method, descending):
    return [item for _, members in groupby(sources, key=lambda item: (item.segment, item.folder))
            for item in sort_sources(members, method, descending)]


def edit_segments(sources, selection, action, *, label="", duration="", repeat=1):
    """Return a replacement queue. Adjacent occurrences of one segment stay together."""
    selected = set(selection)
    result = list(sources)
    groups = list(segment_ranges(sources))
    if not selected:
        raise ValueError("Select images or segments to edit first.")
    if action in {"up", "down"}:
        blocks = [sources[start:end] for _, start, end in groups]
        indices = [index for index, (_, start, end) in enumerate(groups)
                   if any(item in selected for item in range(start, end))]
        move_selection(blocks, indices, -1 if action == "up" else 1)
        return [item for block in blocks for item in block]
    if action == "split":
        starts = {left for left, _ in selected_ranges(selected)}
        for segment, start, end in groups:
            cuts = [start, *(index for index in range(start + 1, end) if index in starts), end]
            if len(cuts) > 2:
                for part, (left, right) in enumerate(zip(cuts, cuts[1:]), 1):
                    name = f"{segment.label if segment else 'Segment'} {part}"
                    new = Segment(name, segment.duration if segment else "",
                                  segment.repeat if segment else 1)
                    result[left:right] = [replace(item, segment=new) for item in sources[left:right]]
        return result
    for start, end in reversed(list(selected_ranges(selected))):
        if action == "reverse":
            result[start:end] = reversed(sources[start:end])
        elif action == "duplicate":
            copies = []
            for segment, left, right in segment_ranges(sources[start:end]):
                new = replace(segment, identity=uuid4().hex) if segment else None
                copies.extend(replace(item, identity=uuid4().hex, segment=new)
                              for item in sources[start + left:start + right])
            # Insert after the last containing segment to keep the original segment intact.
            insert = next(right for _, left, right in groups if left < end <= right)
            result[insert:insert] = copies
        elif action == "segment":
            new = Segment(label or "Segment", duration, repeat)
            result[start:end] = [replace(item, segment=new) for item in sources[start:end]]
        else:
            raise ValueError("Unknown sequence edit.")
    # A new segment can cut an existing group into two independently editable parts.
    seen = set()
    for segment, start, end in segment_ranges(result):
        if segment is not None and segment.identity in seen:
            new = replace(segment, identity=uuid4().hex)
            result[start:end] = [replace(item, segment=new) for item in result[start:end]]
        if segment is not None:
            seen.add(segment.identity)
    return result


class History:
    def __init__(self, limit=20):
        self.undo = deque(maxlen=limit)
        self.redo = deque(maxlen=limit)

    def record(self, items, selection):
        self.undo.append((tuple(items), tuple(selection)))
        self.redo.clear()

    def restore(self, items, selection, redo=False):
        source, target = (self.redo, self.undo) if redo else (self.undo, self.redo)
        if source:
            target.append((tuple(items), tuple(selection)))
            return source.pop()
        return None
