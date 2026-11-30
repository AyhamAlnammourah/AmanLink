"""Disable multipart disk rollover on routes bounded by RequestSecurity."""
from fastapi import HTTPException
from fastapi.routing import APIRoute
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.requests import Request

from core.image_privacy import MAX_IMAGE_PRIVACY_REQUEST_BYTES


class MemoryMultipartParser(MultiPartParser):
    # The request middleware rejects bytes beyond this ceiling before parsing.
    spool_max_size = MAX_IMAGE_PRIVACY_REQUEST_BYTES + 1

    async def parse(self):
        try:
            return await super().parse()
        except BaseException:
            # Body limits, disconnects and cancellation can come from the
            # request stream before Starlette returns ownership of the form.
            for stream in self._files_to_close_on_error:
                stream.close()
            raise


class MemoryUploadRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def parse_upload(request: Request):
            media_type = request.headers.get('content-type', '').partition(';')[0].strip().lower()
            if media_type != 'multipart/form-data':
                return await handle(request)
            parser = MemoryMultipartParser(request.headers, request.stream(), max_files=1, max_fields=8,
                                           max_part_size=64 * 1024)
            try:
                form = await parser.parse()
            except MultiPartException:
                raise HTTPException(422, 'Invalid upload / رفع غير صالح') from None
            request._form = form  # FastAPI's normal Form/File binding consumes the cached form.
            try:
                return await handle(request)
            finally:
                await form.close()

        return parse_upload
