"""Read display metadata without modifying music files.

Some older MP3 tags contain GBK or Big5 bytes in ID3's Latin-1 text fields.
Only those fields are candidates for repair; valid Unicode tags are untouched.
"""
from pathlib import Path
import re


def _cjk(ch: str) -> bool:
    return '\u3400' <= ch <= '\u9fff'


def repair_legacy_id3(text: str, reference: str = '', legacy_context: bool = False) -> str:
    if not text or text.isascii():
        return text
    try:
        raw = text.encode('latin-1')
    except UnicodeEncodeError:
        return text
    # A normal European name with isolated accents is not a broken Chinese tag.
    runs = re.findall(r'[\x80-\xff]+', text)
    suspicious = (any(0x80 <= ord(c) < 0xa0 for c in text)
                  or any(len(r) >= 4 and any(not c.isalpha() for c in r) for r in runs)
                  or any(len(r) >= (4 if legacy_context else 6) for r in runs))
    ref_cjk = {c for c in reference if _cjk(c)}
    good = []
    for encoding in ('utf-8', 'gbk', 'cp950'):
        try:
            candidate = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        cjk = [c for c in candidate if _cjk(c)]
        if any(ord(c) < 32 for c in candidate) or not cjk:
            continue
        # Overlap with the file name; Big5 tags are traditional while names may be simplified.
        overlap = sum(c in ref_cjk for c in cjk) / len(cjk) if ref_cjk else 0.0
        matched = candidate in reference or overlap >= 0.5
        non_ascii = [c for c in candidate if not c.isascii()]
        if matched or (len(cjk) >= 2 and suspicious and len(cjk) >= len(non_ascii) * 0.75):
            good.append((matched, overlap, candidate))
    if good:
        best = max(good, key=lambda g: (g[0], g[1]))
        return best[2]
    return text


def read_metadata(path: str) -> tuple[str, str]:
    name = Path(path).stem
    try:
        from mutagen import File
        from mutagen.easyid3 import EasyID3
        from mutagen.id3 import ID3, Encoding

        audio = File(path, easy=True)
        if audio is None or not audio.tags:
            return name, ''
        values = []
        for key in ('title', 'artist'):
            value = audio.tags.get(key)
            values.append(str(value[0]) if isinstance(value, list) and value
                          else str(value) if value else '')
        if isinstance(audio.tags, EasyID3):
            # Read encoding flags explicitly; never reinterpret a valid UTF tag.
            try:
                tags = ID3(path)
                legacy_context = False
                for i, key in enumerate(('TIT2', 'TPE1')):
                    frame = tags.get(key)
                    if frame is not None and frame.encoding == Encoding.LATIN1:
                        original = values[i]
                        values[i] = repair_legacy_id3(original, name, legacy_context)
                        legacy_context = legacy_context or values[i] != original
            except Exception:
                pass  # Preserve already-read metadata if legacy inspection fails.
        return values[0] or name, values[1]
    except Exception:
        return name, ''
