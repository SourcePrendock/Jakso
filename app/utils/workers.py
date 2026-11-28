"""
JAKSO - QThread Worker Base Classes
"""

from PySide6.QtCore import QThread, Signal, QObject


class WorkerSignals(QObject):
    """Signals for worker threads."""
    started = Signal()
    progress = Signal(int, str)  # percentage, message
    step_completed = Signal(str, bool, str)  # step_name, success, detail
    result = Signal(object)  # result data
    error = Signal(str)  # error message
    finished = Signal()
    cancelled = Signal()
    log = Signal(str)  # log message


class BaseWorker(QThread):
    """Base worker thread for long-running operations."""

    signals = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.signals = WorkerSignals()
        self._cancelled = False

    def cancel(self):
        """Request cancellation of the worker."""
        self._cancelled = True

    def is_cancelled(self) -> bool:
        """Check if cancellation was requested."""
        return self._cancelled

    def emit_progress(self, percent: int, message: str = ""):
        """Emit progress update."""
        if not self._cancelled:
            self.signals.progress.emit(percent, message)

    def emit_step(self, name: str, success: bool, detail: str = ""):
        """Emit step completion."""
        self.signals.step_completed.emit(name, success, detail)

    def emit_log(self, message: str):
        """Emit log message."""
        self.signals.log.emit(message)

    def run(self):
        """Override in subclasses."""
        self.signals.started.emit()
        try:
            result = self.execute()
            if not self._cancelled:
                self.signals.result.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))
        finally:
            if self._cancelled:
                self.signals.cancelled.emit()
            self.signals.finished.emit()

    def execute(self):
        """Override this method with the actual work."""
        raise NotImplementedError


class CommandWorker(BaseWorker):
    """Worker that executes a shell command."""

    def __init__(self, command: str, timeout: int = 300, parent=None):
        super().__init__(parent)
        self.command = command
        self.timeout = timeout
        self._process = None

    def execute(self):
        import subprocess
        try:
            self._process = subprocess.Popen(
                self.command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            stdout, stderr = self._process.communicate(timeout=self.timeout)
            return {
                "returncode": self._process.returncode,
                "stdout": stdout,
                "stderr": stderr,
            }
        except subprocess.TimeoutExpired:
            if self._process:
                self._process.kill()
            return {"returncode": -1, "stdout": "", "stderr": "Timeout"}
        except Exception as e:
            return {"returncode": -1, "stdout": "", "stderr": str(e)}

    def cancel(self):
        super().cancel()
        if self._process:
            try:
                self._process.terminate()
            except Exception:
                pass


class SequentialWorker(BaseWorker):
    """Worker that executes a sequence of steps."""

    def __init__(self, steps: list, parent=None):
        """
        steps: list of dicts with 'name', 'func', 'args' (optional)
        """
        super().__init__(parent)
        self.steps = steps

    def execute(self):
        results = []
        total = len(self.steps)

        for i, step in enumerate(self.steps):
            if self.is_cancelled():
                break

            name = step.get("name", f"Step {i + 1}")
            func = step["func"]
            args = step.get("args", ())
            kwargs = step.get("kwargs", {})

            percent = int((i / total) * 100)
            self.emit_progress(percent, f"Ejecutando: {name}")

            try:
                result = func(*args, **kwargs)
                self.emit_step(name, True, str(result) if result else "")
                results.append({"name": name, "success": True, "result": result})
            except Exception as e:
                self.emit_step(name, False, str(e))
                results.append({"name": name, "success": False, "error": str(e)})

        self.emit_progress(100, "Completado")
        return results

