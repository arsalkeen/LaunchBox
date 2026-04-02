from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from app.framework.contracts import ScriptContract


class ScriptListPanel(QWidget):
    plugin_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._all_plugins: list[ScriptContract] = []

        title = QLabel("Tools", self)
        title.setStyleSheet("font-weight: 700; font-size: 16px;")

        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Search by name, category, or tags")

        self.category_filter = QComboBox(self)
        self.category_filter.addItem("All Categories", "")

        self.list_widget = QListWidget(self)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.search_input)
        layout.addWidget(self.category_filter)
        layout.addWidget(self.list_widget, 1)

        self.search_input.textChanged.connect(self._refresh)
        self.category_filter.currentIndexChanged.connect(self._refresh)
        self.list_widget.currentItemChanged.connect(self._on_item_changed)

    def set_plugins(self, plugins: list[ScriptContract]) -> None:
        self._all_plugins = plugins
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("All Categories", "")
        for category in sorted({p.category for p in plugins if p.category}):
            self.category_filter.addItem(category, category)
        self.category_filter.blockSignals(False)
        self._refresh()

    def _refresh(self) -> None:
        query = self.search_input.text().strip().lower()
        category = self.category_filter.currentData() or ""

        self.list_widget.clear()
        for plugin in self._all_plugins:
            if category and plugin.category != category:
                continue
            searchable = " ".join(
                [plugin.name, plugin.id, plugin.description, plugin.category or "", " ".join(plugin.tags)]
            ).lower()
            if query and query not in searchable:
                continue

            danger = " [DANGEROUS]" if plugin.dangerous else ""
            category_text = f"[{plugin.category}] " if plugin.category else ""
            item = QListWidgetItem(f"{category_text}{plugin.name}{danger}")
            item.setData(256, plugin.id)
            item.setToolTip(plugin.description)
            self.list_widget.addItem(item)

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def set_selected_plugin(self, plugin_id: str) -> None:
        for index in range(self.list_widget.count()):
            item = self.list_widget.item(index)
            if item.data(256) == plugin_id:
                self.list_widget.setCurrentItem(item)
                return

    def _on_item_changed(self, current: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
        if current is None:
            return
        script_id = current.data(256)
        if isinstance(script_id, str):
            self.plugin_selected.emit(script_id)
