from pathlib import Path
from datetime import datetime


class AuditLogger:
    """
    Central logger for the session-based Digital Lab OS Simulator.

    Required CCP metrics:
    - Memory utilization and page faults
    - Disk I/O performance
    - File system operations
    - Security violations
    - Session activity
    """

    def __init__(self, log_dir="logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        self.files = {
            "memory": self.log_dir / "memory_report.txt",
            "storage": self.log_dir / "storage_report.txt",
            "disk": self.log_dir / "disk_report.txt",
            "security": self.log_dir / "security_report.txt",
            "session": self.log_dir / "session_log.txt",
            "audit": self.log_dir / "audit_log.txt",
        }

        for file_path in self.files.values():
            file_path.touch(exist_ok=True)

    def _now(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def log(self, category, message):
        category = category.lower()
        file_path = self.files.get(category, self.files["audit"])
        line = f"[{self._now()}] {message}\n"

        with open(file_path, "a", encoding="utf-8") as file:
            file.write(line)

        if category != "audit":
            with open(self.files["audit"], "a", encoding="utf-8") as file:
                file.write(f"[{self._now()}] [{category.upper()}] {message}\n")

    def memory(self, message):
        self.log("memory", message)

    def storage(self, message):
        self.log("storage", message)

    def disk(self, message):
        self.log("disk", message)

    def security(self, message):
        self.log("security", message)

    def session(self, message):
        self.log("session", message)

    def audit(self, message):
        self.log("audit", message)
