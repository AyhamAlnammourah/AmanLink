"""On-demand Windows process-tree limits with a shared machine gate."""
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

MIB = 1024 * 1024
GATE_NAME = 'Global\\AmanLinkXHeavy-v1'
MAX_JOB_PROCESS_IDS = 16
_local_gate = threading.Lock()
ERRORS = {
    'busy': ('Another intensive analysis is running. Retry shortly.', 'يجري تحليل كثيف آخر. حاول بعد قليل.'),
    'memory': ('Available memory is insufficient for this analysis. Retry when memory is available.', 'الذاكرة المتاحة لا تكفي لهذا التحليل. حاول عندما تتوفر ذاكرة.'),
    'timeout': ('This analysis reached its execution limit.', 'وصل هذا التحليل إلى حد مدة التنفيذ.'),
    'output_limit': ('This analysis exceeded its result size limit.', 'تجاوز هذا التحليل الحد المسموح لحجم النتيجة.'),
    'unavailable': ('Bounded execution is unavailable. This check was not completed.', 'التنفيذ المحدود غير متاح. لم يكتمل هذا الفحص.'),
    'worker_failed': ('The analysis worker could not complete this check.', 'تعذّر على عامل التحليل إكمال هذا الفحص.'),
    'invalid_input': ('The analysis input is invalid or exceeds its limit.', 'مدخل التحليل غير صالح أو يتجاوز الحد المسموح.'),
}


class ResourceUnavailable(RuntimeError):
    def __init__(self, code):
        self.code = code
        en, ar = ERRORS[code]
        self.detail = {'code': 'resource_' + code, 'status': 'unavailable', 'en': en, 'ar': ar}
        super().__init__(en)


@dataclass(frozen=True)
class Limits:
    memory_mib: int = 512
    timeout_seconds: float = 300
    reserve_mib: int = 1024
    input_bytes: int = 12 * MIB
    output_bytes: int = 2 * MIB

    def __post_init__(self):
        bounds = ((self.memory_mib, 64, 2048), (self.timeout_seconds, .05, 600),
                  (self.reserve_mib, 64, 4096), (self.input_bytes, 1, 12 * MIB),
                  (self.output_bytes, 1, 16 * MIB))
        if any(isinstance(value, bool) or not isinstance(value, (int, float))
               or not low <= value <= high for value, low, high in bounds):
            raise ValueError('Invalid resource limits')
        if any(not isinstance(value, int) for value in
               (self.memory_mib, self.reserve_mib, self.input_bytes, self.output_bytes)):
            raise ValueError('Integer resource limit required')

    @classmethod
    def configured(cls, profile='evaluation'):
        profiles = {'evaluation': (128, 300), 'lab': (64, 5), 'inference': (64, 5),
                    'training': (256, 600), 'diagnostic': (64, 5), 'worker_client': (64, 100)}
        if profile not in profiles:
            raise ResourceUnavailable('invalid_input')
        memory, seconds = profiles[profile]
        try:
            prefix = 'AMANLINK_X_' + profile.upper()
            return cls(memory_mib=int(os.environ.get(prefix + '_MEMORY_MIB', memory)),
                       timeout_seconds=float(os.environ.get(prefix + '_TIMEOUT_SECONDS', seconds)),
                       reserve_mib=int(os.environ.get('AMANLINK_X_RESERVE_MIB', 256)))
        except ValueError:
            raise ResourceUnavailable('unavailable') from None


class MemoryStatus(ctypes.Structure):
    _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD),
                ('total_physical', ctypes.c_ulonglong), ('available_physical', ctypes.c_ulonglong),
                ('total_commit', ctypes.c_ulonglong), ('available_commit', ctypes.c_ulonglong),
                ('total_virtual', ctypes.c_ulonglong), ('available_virtual', ctypes.c_ulonglong),
                ('extended', ctypes.c_ulonglong)]


class BasicJobLimits(ctypes.Structure):
    _fields_ = [('process_time', ctypes.c_longlong), ('job_time', ctypes.c_longlong),
                ('flags', wintypes.DWORD), ('minimum_working_set', ctypes.c_size_t),
                ('maximum_working_set', ctypes.c_size_t), ('active_process_limit', wintypes.DWORD),
                ('affinity', ctypes.c_size_t), ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]


class ExtendedJobLimits(ctypes.Structure):
    _fields_ = [('basic', BasicJobLimits), ('io', ctypes.c_ulonglong * 6),
                ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t),
                ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]


class JobAccounting(ctypes.Structure):
    _fields_ = [('user_time', ctypes.c_longlong), ('kernel_time', ctypes.c_longlong),
                ('period_user', ctypes.c_longlong), ('period_kernel', ctypes.c_longlong),
                ('page_faults', wintypes.DWORD), ('total_processes', wintypes.DWORD),
                ('active_processes', wintypes.DWORD), ('terminated_processes', wintypes.DWORD)]


class JobProcessIds(ctypes.Structure):
    _fields_ = [('assigned', wintypes.DWORD), ('count', wintypes.DWORD), ('ids', ctypes.c_size_t * MAX_JOB_PROCESS_IDS)]


class ProcessMemory(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('faults', wintypes.DWORD),
                ('peak_rss', ctypes.c_size_t), ('rss', ctypes.c_size_t),
                ('peak_paged', ctypes.c_size_t), ('paged', ctypes.c_size_t),
                ('peak_nonpaged', ctypes.c_size_t), ('nonpaged', ctypes.c_size_t),
                ('pagefile', ctypes.c_size_t), ('peak_pagefile', ctypes.c_size_t)]


def windows_api():
    if os.name != 'nt':
        raise ResourceUnavailable('unavailable')
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    signatures = {
        'CreateMutexW': (wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]),
        'CreateJobObjectW': (wintypes.HANDLE, [ctypes.c_void_p, wintypes.LPCWSTR]),
        'WaitForSingleObject': (wintypes.DWORD, [wintypes.HANDLE, wintypes.DWORD]),
        'ReleaseMutex': (wintypes.BOOL, [wintypes.HANDLE]),
        'CloseHandle': (wintypes.BOOL, [wintypes.HANDLE]),
        'SetInformationJobObject': (wintypes.BOOL, [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]),
        'QueryInformationJobObject': (wintypes.BOOL, [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]),
        'AssignProcessToJobObject': (wintypes.BOOL, [wintypes.HANDLE, wintypes.HANDLE]),
        'TerminateJobObject': (wintypes.BOOL, [wintypes.HANDLE, wintypes.UINT]),
        'GlobalMemoryStatusEx': (wintypes.BOOL, [ctypes.POINTER(MemoryStatus)]),
        'OpenProcess': (wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]),
        'K32GetProcessMemoryInfo': (wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]),
    }
    for name, (restype, argtypes) in signatures.items():
        function = getattr(api, name)
        function.restype, function.argtypes = restype, argtypes
    return api


def available_memory():
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not windows_api().GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ResourceUnavailable('unavailable')
    return {'available_bytes': status.available_physical, 'commit_available_bytes': status.available_commit,
            'visible_bytes': status.total_physical}


class MachineGate:
    def __enter__(self):
        if not _local_gate.acquire(blocking=False):
            raise ResourceUnavailable('busy')
        try:
            self._acquire()
        except BaseException:
            _local_gate.release()
            raise
        return self

    def _acquire(self):
        if os.name == 'posix':
            import fcntl
            path = Path(tempfile.gettempdir()) / ('amanlink-x-heavy-' + str(os.getuid()) + '.lock')
            self.handle = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
            try:
                fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                os.close(self.handle)
                raise ResourceUnavailable('busy') from None
            return
        self.api = windows_api()
        self.handle = self.api.CreateMutexW(None, False, GATE_NAME)
        if not self.handle:
            raise ResourceUnavailable('unavailable')
        result = self.api.WaitForSingleObject(self.handle, 0)
        if result not in (0, 0x80):
            self.api.CloseHandle(self.handle)
            raise ResourceUnavailable('busy' if result == 0x102 else 'unavailable')

    def __exit__(self, *args):
        if os.name == 'posix':
            os.close(self.handle)
        else:
            self.api.ReleaseMutex(self.handle)
            self.api.CloseHandle(self.handle)
        _local_gate.release()


class ProcessJob:
    def __init__(self, limits, *, max_processes=8):
        if type(max_processes) is not int or not 1 <= max_processes <= MAX_JOB_PROCESS_IDS:
            raise ValueError('Invalid process count limit')
        self.api = windows_api()
        self.handle = self.api.CreateJobObjectW(None, GATE_NAME + '-job')
        if not self.handle:
            raise ResourceUnavailable('unavailable')
        try:
            accounting = self.accounting()
            if accounting.active_processes:
                raise ResourceUnavailable('busy')
            settings = ExtendedJobLimits()
            settings.basic.flags = 0x2000 | 0x200 | 0x8  # kill on close, job commitment, process count
            settings.basic.active_process_limit = max_processes
            settings.job_memory = limits.memory_mib * MIB
            if not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(settings), ctypes.sizeof(settings)):
                raise ResourceUnavailable('unavailable')
            cpu_limit = (wintypes.DWORD * 2)(0x1 | 0x4, max(1, 10000 // (os.cpu_count() or 1)))
            if not self.api.SetInformationJobObject(self.handle, 15, ctypes.byref(cpu_limit), ctypes.sizeof(cpu_limit)):
                raise ResourceUnavailable('unavailable')
        except BaseException:
            self.api.CloseHandle(self.handle)
            raise

    def query(self, info_class, structure):
        result = structure()
        if not self.api.QueryInformationJobObject(self.handle, info_class, ctypes.byref(result), ctypes.sizeof(result), None):
            raise ResourceUnavailable('unavailable')
        return result

    def accounting(self):
        return self.query(1, JobAccounting)

    def assign(self, process):
        if not self.api.AssignProcessToJobObject(self.handle, int(process._handle)):
            raise ResourceUnavailable('unavailable')

    def metrics(self):
        memory = self.query(9, ExtendedJobLimits)
        accounting = self.accounting()
        return {'peak_commit_bytes': memory.peak_job,
                'cpu_seconds': round((accounting.user_time + accounting.kernel_time) / 10_000_000, 6),
                'processes': accounting.total_processes}

    def resident_bytes(self):
        processes = self.query(3, JobProcessIds)
        resident = 0
        for pid in processes.ids[:processes.count]:
            handle = self.api.OpenProcess(0x400 | 0x10, False, pid)
            if not handle:
                continue  # Processes can exit between enumeration and opening.
            try:
                memory = ProcessMemory()
                memory.size = ctypes.sizeof(memory)
                if self.api.K32GetProcessMemoryInfo(handle, ctypes.byref(memory), memory.size):
                    resident += memory.rss
            finally:
                self.api.CloseHandle(handle)
        return resident

    def close(self):
        self.api.TerminateJobObject(self.handle, 1)
        deadline = time.monotonic() + 5
        while self.accounting().active_processes and time.monotonic() < deadline:
            time.sleep(.01)
        self.api.CloseHandle(self.handle)


@dataclass(frozen=True)
class Execution:
    data: dict
    metrics: dict


def worker_environment():
    allowed = ('SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE', 'TEMP', 'TMP')
    environment = {key: os.environ[key] for key in allowed if key in os.environ}
    environment.update(PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
                       OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    return environment


def execute(operation, payload, *, limits=None):
    profiles = {'build_url_features': 'evaluation', 'scan_quality': 'evaluation', 'evaluate': 'evaluation', 'evaluate_v2': 'evaluation', 'benchmark': 'evaluation',
                'diagnostic': 'diagnostic', 'controlled_lab': 'lab', 'train_model': 'training', 'train_feature_model': 'training',
                'infer_model': 'inference', 'compare_model': 'evaluation', 'evaluate_model': 'evaluation', 'train_apg': 'training',
                'isolated_client': 'worker_client', 'evaluate_controlled': 'evaluation'}
    if operation not in profiles or not isinstance(payload, dict):
        raise ResourceUnavailable('invalid_input')
    if operation in ('evaluate', 'evaluate_v2', 'benchmark', 'compare_model', 'evaluate_model'):
        from core.link_identity import entity_context
        context = entity_context.get()
        if context is not None:
            payload = {**payload, '_official_context': context}
    limits = limits or Limits.configured(profiles[operation])
    try:
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')
    except (TypeError, ValueError):
        raise ResourceUnavailable('invalid_input') from None
    if len(encoded) > limits.input_bytes:
        raise ResourceUnavailable('invalid_input')
    with MachineGate():
        memory = available_memory()
        required = (limits.reserve_mib + limits.memory_mib) * MIB
        if min(memory['available_bytes'], memory['commit_available_bytes']) < required:
            raise ResourceUnavailable('memory')
        return _run(operation, encoded, limits, memory)


def _run(operation, encoded, limits, memory):
    job = ProcessJob(limits)
    process = None
    threads = []
    output = bytearray()
    oversized = threading.Event()
    sampled_peak_rss = 0
    start = time.monotonic()
    try:
        worker = Path(__file__).resolve().parents[1] / 'tools' / 'bounded_worker.py'
        executable = sys.executable
        if operation in ('train_model', 'train_feature_model', 'train_apg'):
            executable = str(worker.parents[2] / '.run' / 'research-env' / 'Scripts' / 'python.exe')
            if not Path(executable).is_file():
                raise ResourceUnavailable('unavailable')
        process = subprocess.Popen([executable, '-I', '-B', str(worker), operation],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   env=worker_environment(), creationflags=subprocess.CREATE_NO_WINDOW,
                                   close_fds=True)
        job.assign(process)

        def read_output():
            while chunk := process.stdout.read(4096):
                if len(output) + len(chunk) > limits.output_bytes:
                    oversized.set()
                    return
                output.extend(chunk)

        def write_input():
            try:
                process.stdin.write(encoded)
                process.stdin.close()
            except (OSError, ValueError):
                pass

        threads = [threading.Thread(target=read_output, daemon=True), threading.Thread(target=write_input, daemon=True)]
        for thread in threads:
            thread.start()
        deadline = start + limits.timeout_seconds
        while process.poll() is None:
            sampled_peak_rss = max(sampled_peak_rss, job.resident_bytes())
            if oversized.is_set():
                raise ResourceUnavailable('output_limit')
            if time.monotonic() >= deadline:
                raise ResourceUnavailable('timeout')
            time.sleep(.01)
        for thread in threads:
            thread.join(timeout=1)
        if oversized.is_set():
            raise ResourceUnavailable('output_limit')
        if process.returncode:
            raise ResourceUnavailable('worker_failed')
        try:
            result = json.loads(output)
        except (ValueError, UnicodeDecodeError):
            raise ResourceUnavailable('worker_failed') from None
        if not isinstance(result, dict) or set(result) != {'status', 'data'}:
            raise ResourceUnavailable('worker_failed')
        if result['status'] != 'ok':
            raise ResourceUnavailable(result['data'] if result['data'] in ERRORS else 'worker_failed')
        if not isinstance(result['data'], dict):
            raise ResourceUnavailable('worker_failed')
        metrics = job.metrics()
        metrics.update(elapsed_seconds=round(time.monotonic() - start, 6),
                       memory_limit_bytes=limits.memory_mib * MIB, available_before_bytes=memory['available_bytes'],
                       sampled_peak_tree_rss_bytes=sampled_peak_rss)
        return Execution(result['data'], metrics)
    except ResourceUnavailable:
        raise
    except OSError:
        raise ResourceUnavailable('unavailable') from None
    finally:
        job.close()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)
            for thread in threads:
                thread.join(timeout=2)
            process.stdin.close()
            process.stdout.close()
            if os.name == 'nt':
                process._handle.Close()
