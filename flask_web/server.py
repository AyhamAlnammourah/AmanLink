"""Default loopback Waitress server with bounded, non-spooling upload ingress."""
import argparse
import os
from copy import copy
from threading import BoundedSemaphore
from time import monotonic

from waitress.channel import HTTPChannel
from waitress.parser import HTTPRequestParser
from waitress.server import create_server
from waitress.utilities import Error, RequestEntityTooLarge
from engine.core.resource_limits import Limits, ResourceUnavailable, available_memory

from . import create_app
from .upload_privacy import IMAGE_REQUEST_LIMIT, MIB, SMALL_REQUEST_LIMIT, body_limit


class UploadBusy(Error):
    code = 503
    reason = 'Service Unavailable'


class UploadTimeout(Error):
    code = 408
    reason = 'Request Timeout'


def enough_upload_memory(length):
    if os.name != 'nt' or length <= 16 * MIB:
        return True
    try:
        memory = available_memory()
        reserve = Limits.configured('lab').reserve_mib * MIB
        return min(memory['available_bytes'], memory['commit_available_bytes']) >= reserve + 3 * length
    except ResourceUnavailable:
        return False


class BoundedRequestParser(HTTPRequestParser):
    upload_slot = BoundedSemaphore(1)
    deadline_seconds = 60

    def __init__(self, adj):
        super().__init__(copy(adj))
        self.deadline = monotonic() + self.deadline_seconds
        self.slot = self.upload_slot
        self.holds_upload_slot = False
        self.closed = False

    def reject(self, error):
        self.error = error
        self.expect_continue = False
        self.completed = True

    def parse_header(self, header_plus):
        super().parse_header(header_plus)
        content_type = self.headers.get('CONTENT_TYPE', '')
        limit = body_limit(self.path, content_type)
        self.adj.max_request_body_size = min(limit + 1, self.adj.max_request_body_size)
        if self.content_length > limit:
            self.reject(RequestEntityTooLarge('Upload exceeds its size limit / تجاوز الرفع الحد المسموح'))
        elif self.body_rcv is not None and limit > SMALL_REQUEST_LIMIT:
            if not enough_upload_memory(limit if self.chunked else self.content_length):
                self.reject(UploadBusy('Not enough memory for this upload / الذاكرة المتاحة غير كافية لهذا الرفع'))
                return
            self.holds_upload_slot = self.slot.acquire(blocking=False)
            if not self.holds_upload_slot:
                self.reject(UploadBusy('Upload is busy. Try again shortly. / الرفع مشغول. حاول مجدداً بعد قليل.'))

    def received(self, data):
        if monotonic() >= self.deadline:
            self.reject(UploadTimeout('Upload timed out / انتهت مهلة الرفع'))
            return len(data)
        consumed = super().received(data)
        return len(data) if self.error else consumed

    def close(self):
        if not self.closed:
            self.closed = True
            try:
                super().close()
            finally:
                if self.holds_upload_slot:
                    self.slot.release()


class BoundedChannel(HTTPChannel):
    parser_class = BoundedRequestParser

    def handle_close(self):
        with self.requests_lock:
            # Completed requests belong to the servicing thread. Only close the
            # receiving parser here, including an abandoned partial upload.
            if self.request is not None:
                self.request.close()
                self.request = None
        super().handle_close()


def make_server(application, port=8080):
    server = create_server(application, host='127.0.0.1', port=port, threads=4,
                           connection_limit=16, cleanup_interval=2, channel_timeout=20,
                           max_request_body_size=IMAGE_REQUEST_LIMIT + 1, max_request_header_size=32768,
                           inbuf_overflow=IMAGE_REQUEST_LIMIT + MIB,
                           outbuf_overflow=17 * MIB, outbuf_high_watermark=17 * MIB,
                           log_socket_errors=False)
    server.channel_class = BoundedChannel
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8080)
    make_server(create_app(), parser.parse_args().port).run()
