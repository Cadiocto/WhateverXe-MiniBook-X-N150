"""One strict stage decoder shared by inspection and sealing."""
import json
from pathlib import Path
import re


class RequestError(ValueError):
    pass


def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise RequestError('DUPLICATE_KEY')
    return dict(pairs)


def invalid_number(_):
    raise RequestError('INVALID_JSON')


def read_request(path):
    try:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise RequestError('NOT_REGULAR')
        data = json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                          parse_constant=invalid_number)
    except FileNotFoundError:
        raise RequestError('MISSING') from None
    except (UnicodeError,json.JSONDecodeError,RecursionError):
        raise RequestError('INVALID_JSON') from None
    except OSError:
        raise RequestError('UNREADABLE') from None
    except RequestError:
        raise
    except ValueError:
        raise RequestError('INVALID_JSON') from None
    if not isinstance(data,dict) or not isinstance(data.get('stage'),str):
        raise RequestError('INVALID_SCHEMA')
    if not re.fullmatch(r'(?:(?:A[01]|R4|N4|R5|R6|R7)-R[0-9]{2,3}|R7-F0[23]|R8-S(?:0[1-9]|10)|R9-U0[12345]|R10-K0[12]|R10-X0[123]|R11-P0[123456789]|R11-P10|R11-P11|R11-N0[12]|R12-D01|R12-J0[12]|R12-K0[12]|R12-REPLAY)',data['stage']):
        raise RequestError('INVALID_STAGE')
    if data['stage']=='R12-REPLAY' and (data.get('scope')!='REPLAY' or
            set(data)!={'reason','scope','stage'} or not data['reason']):
        raise RequestError('INVALID_SCOPE')
    if data['stage'] in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02') and (data.get('scope')!='INVENTORY' or
            set(data)!={'reason','scope','stage'} or not data['reason']):
        raise RequestError('INVALID_SCOPE')
    if data['stage'] in ('R11-N01','R11-N02') and (data.get('scope')!='PROFILES' or
            set(data)!={'reason','scope','stage'} or not data['reason']):
        raise RequestError('INVALID_SCOPE')
    if data['stage'].startswith('R10-X') and (data.get('scope')!='SESSION' or
            set(data)!={'reason','scope','stage'} or not data['reason']):
        raise RequestError('INVALID_SCOPE')
    if data['stage'].startswith('R10-K') and (data.get('scope')!='TABLES' or
            set(data)!={'reason','scope','stage'} or not data['reason']):
        raise RequestError('INVALID_SCOPE')
    if data['stage'].startswith('R9-') and (data.get('scope')!='UNIFIED' or
            set(data)-{'reason','scope','stage'}):
        raise RequestError('INVALID_SCOPE')
    if 'reason' in data and not isinstance(data['reason'],str):
        raise RequestError('INVALID_SCHEMA')
    if data['stage'] in ('R8-S01','R8-S02','R8-S03') and data.get('scope')!='ABC':
        raise RequestError('INVALID_SCOPE')
    if data['stage']=='R8-S04' and data.get('scope')!='BC':
        raise RequestError('INVALID_SCOPE')
    if data['stage'] in ('R8-S05','R8-S07','R8-S08','R8-S09','R8-S10') and data.get('scope')!='C':
        raise RequestError('INVALID_SCOPE')
    if data['stage']=='R8-S06' and data.get('scope')!='AB':
        raise RequestError('INVALID_SCOPE')
    return data


def pair(source,evidence):
    request = read_request(source)
    if read_request(evidence)!=request:
        raise RequestError('MISMATCH')
    return request
