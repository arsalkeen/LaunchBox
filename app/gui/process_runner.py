from __future__ import annotations

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal

from app.framework.packaging import executor_command, executor_environment


class ProcessRunner(QObject):
    started = Signal()
    stdout_text = Signal(str)
    stderr_text = Signal(str)
    finished = Signal(int, str, float)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._process = QProcess(self)
        self._process.readyReadStandardOutput.connect(self._on_stdout)
        self._process.readyReadStandardError.connect(self._on_stderr)
        self._process.started.connect(self.started.emit)
        self._process.finished.connect(self._on_finished)

        self._runtime_ms = 0
        self._cancelled = False
        self._timed_out = False
        self._timing = QTimer(self)
        self._timing.timeout.connect(self._tick)

        self._timeout_timer = QTimer(self)
        self._timeout_timer.setSingleShot(True)
        self._timeout_timer.timeout.connect(self._on_timeout)

    def run(self, script_id: str, payload_json: str, timeout_seconds: int | None = None) -> None:
        if self.is_running():
            self.stderr_text.emit("[framework] A process is already running.\n")
            return

        command = executor_command(script_id, payload_json)
        self._runtime_ms = 0
        self._cancelled = False
        self._timed_out = False
        self._timing.start(100)
        if timeout_seconds:
            self._timeout_timer.start(timeout_seconds * 1000)
        else:
            self._timeout_timer.stop()

        env = QProcessEnvironment.systemEnvironment()
        for key, value in executor_environment().items():
            env.insert(key, value)
        self._process.setProcessEnvironment(env)
        self._process.start(command[0], command[1:])

    def is_running(self) -> bool:
        return self._process.state() != QProcess.ProcessState.NotRunning

    def stop(self) -> None:
        if self.is_running():
            self._cancelled = True
            self._process.terminate()
            QTimer.singleShot(1200, self._kill_if_still_running)

    def _kill_if_still_running(self) -> None:
        if self.is_running():
            self._process.kill()

    def _tick(self) -> None:
        self._runtime_ms += 100

    def _on_timeout(self) -> None:
        if self.is_running():
            self._timed_out = True
            self.stderr_text.emit("[framework] Execution timed out. Terminating process.\n")
            self._process.kill()

    def _on_stdout(self) -> None:
        data = bytes(self._process.readAllStandardOutput()).decode("utf-8", errors="replace")
        if data:
            self.stdout_text.emit(data)

    def _on_stderr(self) -> None:
        data = bytes(self._process.readAllStandardError()).decode("utf-8", errors="replace")
        if data:
            self.stderr_text.emit(data)

    def _on_finished(self, exit_code: int, _status: QProcess.ExitStatus) -> None:
        self._timing.stop()
        self._timeout_timer.stop()

        status = "cancelled" if self._cancelled else "success" if exit_code == 0 else "failed"
        if self._timed_out:
            status = "timeout"
        self.finished.emit(exit_code, status, self._runtime_ms / 1000.0)
