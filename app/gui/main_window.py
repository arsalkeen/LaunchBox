from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSplitter,
    QStatusBar,
)

from app.framework.registry import PluginRegistry
from app.framework.persistence import PersistenceStore

from .script_detail_panel import ScriptDetailPanel
from .script_list_panel import ScriptListPanel
from .styles import app_stylesheet


class MainWindow(QMainWindow):
    def __init__(self, registry: PluginRegistry, persistence: PersistenceStore, parent=None) -> None:
        super().__init__(parent)
        self.registry = registry
        self.persistence = persistence
        self.setWindowTitle("LaunchBox")
        self.resize(1300, 840)

        self.list_panel = ScriptListPanel(self)
        self.detail_panel = ScriptDetailPanel(persistence=self.persistence, parent=self)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self.list_panel)
        splitter.addWidget(self.detail_panel)
        splitter.setSizes([360, 940])

        self.setCentralWidget(splitter)
        self.setStatusBar(QStatusBar(self))
        self.setStyleSheet(app_stylesheet())

        self.list_panel.plugin_selected.connect(self._on_plugin_selected)
        self.detail_panel.running_state_changed.connect(lambda running: self.statusBar().showMessage("Running" if running else "Ready"))

        self.list_panel.set_plugins(self.registry.visible())
        self._restore_state()
        self._setup_menu()

    def _restore_state(self) -> None:
        state = self.persistence.get_window_state()
        width = state.get("width")
        height = state.get("height")
        if isinstance(width, int) and isinstance(height, int):
            self.resize(width, height)

        last = self.persistence.get_last_selected_plugin()
        if last:
            self.list_panel.set_selected_plugin(last)
        elif self.registry.visible():
            self._on_plugin_selected(self.registry.visible()[0].id)

    def _setup_menu(self) -> None:
        menu: QMenu = self.menuBar().addMenu("Diagnostics")
        action = menu.addAction("Show Discovery Diagnostics")
        action.triggered.connect(self._show_diagnostics)

    def _show_diagnostics(self) -> None:
        if not self.registry.diagnostics:
            QMessageBox.information(self, "Diagnostics", "No plugin discovery issues detected.")
            return
        lines = []
        for item in self.registry.diagnostics:
            lines.append(f"[{item.severity}] {item.plugin_id or '<unknown>'}: {item.message}")
        QMessageBox.warning(self, "Diagnostics", "\n".join(lines))

    def _on_plugin_selected(self, plugin_id: str) -> None:
        contract = self.registry.get(plugin_id)
        self.detail_panel.set_plugin(contract)
        self.persistence.set_last_selected_plugin(plugin_id)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.persistence.set_window_state({"width": self.width(), "height": self.height()})
        super().closeEvent(event)


def run_gui(registry: PluginRegistry, persistence: PersistenceStore) -> int:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(registry=registry, persistence=persistence)
    window.show()
    return app.exec()
