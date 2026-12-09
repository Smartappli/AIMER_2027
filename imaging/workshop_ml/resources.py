"""Sample the current imaging process, including when MLflow is offline."""

import shutil
import tempfile
import threading
import time

import psutil


class ProcessResources:
    def __init__(self, directory=None, *, track_transfers=False, device="cpu"):
        self.process = psutil.Process()
        self.directory = directory if directory is not None else tempfile.gettempdir()
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.peak = 0
        self.device = device
        self.accelerator_peak = 0.0
        self.track_transfers = track_transfers
        self.received = self.sent = 0

    def __enter__(self):
        self.started = time.monotonic()
        self.initial_cpu = time.process_time()
        self.initial_io = self.io_counts()
        if self.device != "cpu":
            from .hardware import reset_peak

            reset_peak(self.device)
        self.snapshot()
        self.thread = threading.Thread(target=self.sample, daemon=True)
        self.thread.start()
        return self

    def sample(self):
        while not self.stop.wait(1):
            self.snapshot()

    def io_counts(self):
        try:
            return self.process.io_counters()
        except AttributeError, OSError, psutil.Error:
            return None

    def receive(self, size):
        with self.lock:
            self.received += size

    def sending(self, stream):
        while chunk := stream.read(1024 * 1024):
            with self.lock:
                self.sent += len(chunk)
            yield chunk

    def snapshot(self):
        with self.lock:
            wall = time.monotonic() - self.started
            cpu = time.process_time() - self.initial_cpu
            values = {
                "wall_seconds": round(wall, 3),
                "cpu_seconds": round(cpu, 3),
                "cpu_percent": round(100 * cpu / wall, 2) if wall > 0 else 0,
            }
            if self.track_transfers:
                values.update(network_received_bytes=self.received, network_sent_bytes=self.sent)
            if self.device != "cpu":
                from .hardware import accelerator_sample

                sample = accelerator_sample(self.device)
                if "accelerator_allocated_mib" in sample:
                    self.accelerator_peak = max(
                        self.accelerator_peak,
                        sample["accelerator_allocated_mib"],
                        sample.get("accelerator_peak_mib", 0),
                    )
                    sample["accelerator_peak_mib"] = self.accelerator_peak
                values.update(sample)
            try:
                disk = shutil.disk_usage(self.directory)
                values.update(
                    disk_total_gib=round(disk.total / 2**30, 3),
                    disk_used_gib=round(disk.used / 2**30, 3),
                    disk_free_gib=round(disk.free / 2**30, 3),
                )
            except OSError:
                pass
            current_io = self.io_counts()
            if self.initial_io is not None and current_io is not None:
                values.update(
                    io_read_mib=round(
                        (current_io.read_bytes - self.initial_io.read_bytes) / 2**20, 3
                    ),
                    io_write_mib=round(
                        (current_io.write_bytes - self.initial_io.write_bytes) / 2**20, 3
                    ),
                )
            try:
                rss = self.process.memory_info().rss
            except OSError, psutil.Error:
                return values
            self.peak = max(self.peak, rss)
            return {
                **values,
                "rss_mib": round(rss / 2**20, 2),
                "peak_rss_mib": round(self.peak / 2**20, 2),
            }

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()
