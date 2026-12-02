"""Folder hierarchy view for Studio's existing image queue."""

import tkinter as tk
from tkinter import simpledialog, ttk

import customtkinter as ctk


class FolderView:
    def __init__(self, parent, studio):
        self.studio = studio
        self.selected_folder_id = None
        row = studio.pack_row(parent)
        self.order = tk.StringVar(value="Natural folder name")
        self.descending = tk.BooleanVar(value=False)
        ctk.CTkOptionMenu(row, variable=self.order, width=155,
                          values=["Import order", "Natural folder name", "Alphabetical folder name"]).pack(side="left")
        studio.button(row, "Sort roots", lambda: self.sort(roots=True)).pack(side="right")
        row = studio.pack_row(parent)
        studio.button(row, "Sort children", self.sort, 105).pack(side="left")
        ctk.CTkCheckBox(row, text="Desc", variable=self.descending).pack(side="right")

        row = studio.pack_row(parent)
        row.pack_configure(fill="both", expand=True)
        self.tree = ttk.Treeview(row, columns=("count",), selectmode="browse", show="tree headings", height=8,
                                 style="FrameForge.Treeview")
        self.tree.heading("#0", text="Folders")
        self.tree.heading("count", text="Images")
        self.tree.column("#0", width=146, stretch=True)
        self.tree.column("count", width=66, minwidth=48, stretch=False, anchor="e")
        bar = ctk.CTkScrollbar(row, command=self.tree.yview, width=13)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewOpen>>", self.open_node)
        self.tree.bind("<<TreeviewSelect>>", self.select)
        self.tree.bind("<Control-z>", lambda _: studio.restore_edit())
        self.tree.bind("<Control-y>", lambda _: studio.restore_edit(redo=True))
        self.path = ctk.CTkLabel(studio.pack_row(parent), text="", wraplength=230, justify="left")
        self.path.pack(fill="x")
        row = studio.pack_row(parent)
        studio.button(row, "Up", lambda: self.move(-1), 44).pack(side="left")
        studio.button(row, "Down", lambda: self.move(1), 54).pack(side="left", padx=3)
        studio.button(row, "Rename", self.rename, 66).pack(side="left")
        row = studio.pack_row(parent)
        studio.button(row, "Enable/disable", self.toggle, 97).pack(side="left")
        studio.button(row, "Remove folder", self.remove, 104).pack(side="left", padx=3)

    def style(self, panel, foreground):
        style = ttk.Style(self.tree)
        style.configure("FrameForge.Treeview", background=panel, fieldbackground=panel, foreground=foreground)
        style.map("FrameForge.Treeview", background=[("selected", "#225d9c")], foreground=[("selected", "#ffffff")])

    @property
    def index(self):
        return self.studio.folder_index

    def current(self):
        selection = self.tree.selection()
        return self.index.nodes.get(selection[0]) if selection else None

    def refresh(self):
        selected = self.tree.selection()
        expanded = set()
        pending = list(self.tree.get_children())
        while pending:
            row = pending.pop()
            if self.tree.item(row, "open"):
                expanded.add(row)
            pending.extend(self.tree.get_children(row))
        self.tree.delete(*self.tree.get_children())
        parents = [None]
        while parents:
            parent = parents.pop()
            self.insert_children(parent)
            for node in self.index.children.get(parent, ()):
                if node.identity in expanded:
                    self.tree.item(node.identity, open=True)
                    parents.append(node)
        if selected and self.tree.exists(selected[0]):
            self.tree.selection_set(selected[0])

    def insert_children(self, parent):
        parent_id = parent.identity if parent else ""
        self.tree.delete(*self.tree.get_children(parent_id))
        for node in self.index.children.get(parent, ()):
            direct = self.index.direct.get(node, 0)
            total = len(self.index.members[node])
            count = f"{direct:,}/{total:,}" if direct != total else f"{total:,}"
            suffix = " (off)" if not node.enabled else " (parent off)" if not self.index.enabled[node] else ""
            self.tree.insert(parent_id, tk.END, iid=node.identity, text=node.name + suffix, values=(count,))
            if node in self.index.children:
                self.tree.insert(node.identity, tk.END)

    def open_node(self, _):
        node = self.index.nodes.get(self.tree.focus())
        if node and not any(row in self.index.nodes for row in self.tree.get_children(node.identity)):
            self.insert_children(node)

    def select(self, _):
        node = self.current()
        if node is None:
            self.selected_folder_id = None
            self.path.configure(text="")
            return
        self.path.configure(text=str(node.path))
        if node.identity == self.selected_folder_id:
            return
        self.selected_folder_id = node.identity
        indices = self.index.members[node]
        self.studio.set_list_selection(self.studio.queue, indices)
        self.studio.sync_segment_selection(indices)

    def sort(self, roots=False):
        node = None if roots else self.current()
        if roots or node:
            items = self.index.sorted_siblings(self.studio.items, node, self.order.get(),
                                               self.descending.get())
            self.studio.replace_items(items)

    def move(self, direction):
        node = self.current()
        if node is None:
            return
        siblings = self.index.siblings(node)
        original = siblings.copy()
        position = siblings.index(node)
        neighbor = position + direction
        if 0 <= neighbor < len(siblings):
            siblings[position], siblings[neighbor] = siblings[neighbor], siblings[position]
            self.studio.replace_items(self.index.reorder(self.studio.items, original, siblings))

    def rename(self):
        node = self.current()
        if node:
            label = simpledialog.askstring("Rename folder group", "Display name", initialvalue=node.name,
                                          parent=self.studio.root)
            if label and label.strip() and label.strip() != node.name:
                self.studio.replace_items(self.index.update(self.studio.items, node, label=label.strip()))

    def toggle(self):
        node = self.current()
        if node:
            self.studio.replace_items(self.index.update(self.studio.items, node, enabled=not node.enabled))

    def remove(self):
        node = self.current()
        if node:
            removed = set(self.index.members[node])
            self.studio.replace_items([item for index, item in enumerate(self.studio.items) if index not in removed])
