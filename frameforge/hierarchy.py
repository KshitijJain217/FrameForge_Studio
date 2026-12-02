"""Folder operations on the same ordered source references used for export."""

from dataclasses import replace

from .media import name_key, sort_sources
from .sequence import segment_ranges


class FolderIndex:
    def __init__(self, sources):
        self.nodes = {}
        self.children = {None: {}}
        self.members = {}
        self.direct = {}
        self.enabled = {}
        self.breadcrumbs = {}
        self.active_indices = []
        for index, source in enumerate(sources):
            node = source.folder
            if node is None:
                self.active_indices.append(index)
                continue
            self.direct[node] = self.direct.get(node, 0) + 1
            ancestors = []
            while node is not None:
                ancestors.append(node)
                self.members.setdefault(node, []).append(index)
                node = node.parent
            for node in reversed(ancestors):
                if node.identity not in self.nodes:
                    self.nodes[node.identity] = node
                    self.children.setdefault(node.parent, {})[node] = None
                    self.enabled[node] = node.enabled and self.enabled.get(node.parent, True)
                    parent_name = self.breadcrumbs.get(node.parent)
                    self.breadcrumbs[node] = f"{parent_name} / {node.name}" if parent_name else node.name
            if self.enabled[source.folder]:
                self.active_indices.append(index)

    def siblings(self, node):
        return list(self.children.get(node.parent, ()))

    def reorder(self, sources, before, after):
        positions = sorted(index for node in before for index in self.members[node])
        result = list(sources)
        reordered = (sources[index] for node in after for index in self.members[node])
        for position, item in zip(positions, reordered):
            result[position] = item
        return preserve_repetitions(result)

    def sorted_siblings(self, sources, parent, method, descending=False):
        siblings = list(self.children.get(parent, ()))
        key = (lambda node: node.order) if method == "Import order" else (
            lambda node: name_key(node.name, natural=method == "Natural folder name"))
        return self.reorder(sources, siblings, sorted(siblings, key=key, reverse=descending))

    def update(self, sources, node, **changes):
        updated = {node: replace(node, **changes)}
        renamed = {}
        pending = list(self.children.get(node, ()))
        while pending:
            child = pending.pop()
            updated[child] = replace(child, parent=updated[child.parent])
            pending.extend(self.children.get(child, ()))
        result = list(sources)
        for index in self.members[node]:
            item = sources[index]
            segment = item.segment
            if "label" in changes and item.folder is node and segment and segment.label == node.name:
                if segment not in renamed:
                    renamed[segment] = replace(segment, label=updated[node].name)
                segment = renamed[segment]
            result[index] = replace(item, folder=updated[item.folder], segment=segment)
        return result


def preserve_repetitions(sources):
    repeated = set()
    for segment, _, _ in segment_ranges(sources):
        if segment and segment.repeat > 1:
            if segment.identity in repeated:
                raise ValueError("This order would split a repeating segment. Split the segment or set it to one play first.")
            repeated.add(segment.identity)
    return sources


def global_filename_order(sources, descending):
    return preserve_repetitions(sort_sources(sources, descending=descending))
