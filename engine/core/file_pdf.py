"""Bounded PDF name-token inspection, not a PDF validator or interpreter."""
import re
import zlib
from core.file_archives import Budget, InspectionLimit


def names(data, budget=None):
    """Ignore literal strings, hex strings, comments and encoded stream payloads."""
    output, index, length = set(), 0, len(data)
    iterations = 0
    while index < length:
        iterations += 1
        if budget and iterations % 1024 == 0:
            budget.check()
        char = data[index]
        if char == 37:  # comment
            end = data.find(b'\n', index)
            index = length if end < 0 else end + 1
        elif char == 40:  # balanced literal string
            depth, index = 1, index + 1
            while index < length and depth:
                iterations += 1
                if budget and iterations % 1024 == 0:
                    budget.check()
                if data[index] == 92:
                    index += 2
                    continue
                depth += (data[index] == 40) - (data[index] == 41)
                index += 1
        elif data[index:index+2] in (b'<<', b'>>'):
            index += 2
        elif char == 60 and index+1 < length:
            end = data.find(b'>', index+1)
            index = length if end < 0 else end+1
        elif char == 47:
            end = index+1
            while end < length and data[end] not in b'\x00\t\n\f\r ()<>[]{}/%':
                end += 1
            raw = data[index+1:end]
            raw = re.sub(rb'#([0-9a-fA-F]{2})', lambda m: bytes([int(m.group(1), 16)]), raw)
            output.add(raw)
            if len(output) > 10000 or len(raw) > 1024:
                raise InspectionLimit('pdf_token_limit')
            index = end
        else:
            index += 1
    return output


def inspect_pdf(data, budget=None):
    budget = budget or Budget()
    result = {'status': 'ok', 'javascript': False, 'embedded_files': False, 'encrypted': False,
              'decoded_streams': 0, 'limits_reached': []}
    found = set()
    position = 0
    try:
        budget.check()
        if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-4096:]:
            result['limits_reached'].append('pdf_structure_incomplete')
        for match in re.finditer(rb'(?<![a-zA-Z])stream\r?\n', data):
            if match.start() < position:
                continue
            budget.check()
            found.update(names(data[position:match.start()], budget))
            end = data.find(b'endstream', match.end())
            if end < 0:
                raise InspectionLimit('pdf_structure_incomplete')
            dictionary = data[max(position, match.start()-4096):match.start()]
            tokens = names(dictionary, budget)
            payload = data[match.end():end]
            direct_length = re.search(rb'/Length\s+(\d+)(?!\d)(?!\s+\d+\s+R)\b', dictionary)
            if direct_length:
                amount = int(direct_length.group(1))
                if amount > len(payload):
                    raise InspectionLimit('pdf_stream_invalid')
                payload = payload[:amount]
            elif payload.endswith(b'\r\n'):
                payload = payload[:-2]
            elif payload.endswith((b'\r', b'\n')):
                payload = payload[:-1]
            if b'FlateDecode' in tokens or b'Fl' in tokens:
                decoder = zlib.decompressobj()
                decoded = decoder.decompress(payload, 4*1024*1024+1)
                if len(decoded) > 4*1024*1024 or decoder.unconsumed_tail:
                    raise InspectionLimit('pdf_stream_limit')
                if not decoder.eof:
                    raise InspectionLimit('pdf_stream_invalid')
                budget.consume(len(decoded))
                found.update(names(decoded, budget))
                result['decoded_streams'] += 1
            elif b'Filter' in tokens:
                result['limits_reached'].append('pdf_filter_unsupported')
            else:
                found.update(names(payload, budget))
            position = end + len(b'endstream')
        found.update(names(data[position:], budget))
    except InspectionLimit as error:
        result['limits_reached'].append(str(error))
    except zlib.error:
        result['limits_reached'].append('pdf_stream_invalid')
    result['javascript'] = bool(found & {b'JS', b'JavaScript'})
    result['embedded_files'] = bool(found & {b'EmbeddedFiles', b'EmbeddedFile', b'EF'})
    result['encrypted'] = b'Encrypt' in found
    if result['encrypted']:
        result['limits_reached'].append('encrypted_pdf')
    if result['limits_reached']:
        result['status'] = 'inconclusive'
    result['limits_reached'] = sorted(set(result['limits_reached']))
    return result
