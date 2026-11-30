"""Request-scoped metadata-only progress shared by local analyzers and jobs."""
from contextvars import ContextVar

progress_sink = ContextVar('scan_job_progress', default=None)


def scan_progress(phase):
    sink = progress_sink.get()
    if sink is not None:
        sink(phase)
