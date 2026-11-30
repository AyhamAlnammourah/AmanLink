"""Offline Chromium fixture runner with a bounded stdio control channel."""
import asyncio
import base64
import errno
import json
import os
import re
import socket
import sys
import time
from pathlib import Path

from browser_snapshot import FIXTURES, capture_fixture
from browser_stream import stream_fixture


KERNEL_MOUNTS = {
    '/': 'overlay', '/proc': 'proc', '/sys': 'sysfs', '/sys/fs/cgroup': 'cgroup2',
    '/dev': 'tmpfs', '/dev/pts': 'devpts', '/dev/mqueue': 'mqueue', '/dev/shm': 'tmpfs', '/tmp': 'tmpfs',
    '/proc/bus': 'proc', '/proc/fs': 'proc', '/proc/irq': 'proc', '/proc/sys': 'proc', '/proc/sysrq-trigger': 'proc',
    '/proc/acpi': 'tmpfs', '/proc/interrupts': 'tmpfs', '/proc/kcore': 'tmpfs', '/proc/keys': 'tmpfs',
    '/proc/latency_stats': 'tmpfs', '/proc/scsi': 'tmpfs', '/proc/timer_list': 'tmpfs', '/sys/firmware': 'tmpfs',
}
DOCKER_FILES = {'/etc/hostname', '/etc/hosts', '/etc/resolv.conf'}
DOCKER_FILE_ROOT = re.compile(r'/containers/[0-9a-f]{64}/(hostname|hosts|resolv\.conf)$')
NETWORK_DENIALS = {errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EAFNOSUPPORT, errno.EADDRNOTAVAIL}


def require_approved_mounts():
    seen = set()
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left, right = line.split(' - ', 1)
        fields = left.split()
        root, target, options = fields[3:6]
        kind = right.split()[0]
        if target in seen:
            raise ValueError('stacked mount')
        if target in DOCKER_FILES:
            match = DOCKER_FILE_ROOT.search(root)
            if kind != 'ext4' or not match or target != '/etc/' + match[1] or 'ro' not in options.split(','):
                raise ValueError('unexpected Docker configuration mount')
        elif target == '/usr/sbin/docker-init':
            if kind != 'overlay' or root != '/usr/libexec/docker/docker-init' or 'ro' not in options.split(','):
                raise ValueError('unexpected Docker init mount')
        elif KERNEL_MOUNTS.get(target) != kind:
            raise ValueError('unexpected mount')
        seen.add(target)
    if '/tmp' not in seen:
        raise ValueError('missing tmpfs')


def require_no_direct_egress():
    for family, destination in ((socket.AF_INET, ('192.0.2.1', 443)),
                                (socket.AF_INET6, ('2001:db8::1', 443, 0, 0))):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as probe:
                probe.settimeout(.25)
                outcome = probe.connect_ex(destination)
        except OSError as error:
            outcome = error.errno
        if outcome not in NETWORK_DENIALS:
            raise ValueError('native network isolation unverified')


def require_offline_container():
    status = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
    interfaces = sorted(link.name for link in Path('/sys/class/net').iterdir())
    limits = Path('/sys/fs/cgroup')
    memory_cap = int((limits / 'memory.max').read_text())
    process_cap = int((limits / 'pids.max').read_text())
    quota, period = map(int, (limits / 'cpu.max').read_text().split())
    has_capabilities = any(int(status[key], 16) for key in ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb'))
    if (os.getuid() == 0 or interfaces != ['lo'] or has_capabilities
            or status['NoNewPrivs'].strip() != '1' or status['Seccomp'].strip() != '2'
            or not os.statvfs('/').f_flag & os.ST_RDONLY or os.environ.get('HOME') != '/tmp'
            or not 0 < memory_cap <= 384 * 1024 * 1024 or not 0 < process_cap <= 128 or not 0 < quota <= period):
        raise ValueError('container controls missing')
    require_approved_mounts()
    require_no_direct_egress()
    try:
        os.chroot('/tmp')
    except PermissionError:
        return {'uid': os.getuid(), 'interfaces': interfaces, 'memory_cap': memory_cap,
                'process_cap': process_cap, 'worker_chroot_denied': True,
                'mounts_approved': True, 'native_egress_denied': True}
    raise ValueError('worker can change its filesystem root')


class Stdio:
    def __init__(self, reader):
        self.reader = reader

    @staticmethod
    async def send_json(event):
        print(json.dumps(event, separators=(',', ':')), flush=True)

    async def send_bytes(self, frame):
        await self.send_json({'jpeg': base64.b64encode(frame).decode('ascii')})

    async def receive_text(self):
        line = await self.reader.readline()
        if not line or not line.endswith(b'\n'):
            raise EOFError()
        return line[:-1].decode('utf-8')


async def run():
    reader = asyncio.StreamReader(limit=2048)
    transport, _ = await asyncio.get_running_loop().connect_read_pipe(
        lambda: asyncio.StreamReaderProtocol(reader), sys.stdin.buffer)
    channel = Stdio(reader)
    stage = 'admission'
    try:
        await channel.send_json({'isolation': require_offline_container()})
        stage = 'browser'
        async with asyncio.timeout(90):
            await stream_fixture(channel, time.monotonic() + 85)
    except (EOFError, TimeoutError):
        await channel.send_json({'state': 'ended'})
    except Exception:
        await channel.send_json({'state': 'unavailable', 'stage': stage})
        return 1
    finally:
        transport.close()
    return 0


async def run_snapshot(fixture):
    stage = 'admission'
    try:
        await Stdio.send_json({'isolation': require_offline_container()})
        stage = 'snapshot'
        async with asyncio.timeout(25):
            http_status, frame = await capture_fixture(fixture)
        await Stdio.send_json({'state': 'captured', 'origin': 'controlled_fixture', 'http_status': http_status,
                               'jpeg': base64.b64encode(frame).decode('ascii')})
    except Exception:
        await Stdio.send_json({'state': 'unavailable', 'stage': stage})
        return 1
    return 0


async def check_isolation():
    try:
        isolation = require_offline_container()
    except (OSError, ValueError, KeyError):
        await Stdio.send_json({'state': 'unavailable', 'stage': 'admission'})
        return 1
    await Stdio.send_json({'isolation': isolation})
    return 0


if __name__ == '__main__':
    if len(sys.argv) == 1:
        sys.exit(asyncio.run(run()))
    if len(sys.argv) == 3 and sys.argv[1] == '--snapshot-fixture' and sys.argv[2] in FIXTURES:
        sys.exit(asyncio.run(run_snapshot(sys.argv[2])))
    if sys.argv[1:] == ['--check-isolation']:
        sys.exit(asyncio.run(check_isolation()))
    sys.exit(2)
