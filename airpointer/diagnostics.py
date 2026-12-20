"""Process-wide, measured resource counters and a bounded in-memory event log."""
from datetime import datetime
import psutil


class Diagnostics:
    def __init__(self, log):
        self.log = log
        self.log.setMaximumBlockCount(250)
        self.process = psutil.Process()
        self.process.cpu_percent()
        self.cores = psutil.cpu_count() or 1

    def resources(self):
        cpu = self.process.cpu_percent() / self.cores
        mem = self.process.memory_info().rss / 1048576
        return f"{cpu:.1f} %", f"{mem:.1f} MB"

    def write(self, message):
        self.log.appendPlainText(f"{datetime.now():%H:%M:%S}   {message}")
