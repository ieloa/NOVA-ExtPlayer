from pathlib import Path
import struct
import zipfile

WORK = Path("work")
NONE = 0xffffffff
STRING_POOL = 1
START_ELEMENT, END_ELEMENT = 0x102, 0x103
STRING = 3
ANDROID = "http://schemas.android.com/apk/res/android"
ROUTING_PREFERENCE = "com.archos.mediacenter.video.utils.PlaybackPreference"

def u16(data, index):
    return struct.unpack_from("<H", data, index)[0]

def u32(data, index):
    return struct.unpack_from("<I", data, index)[0]

def pack32(*values):
    return struct.pack("<" + "I" * len(values), *values)

def read_length(data, offset, width):
    if width == 1:
        first = data[offset]
        return (((first & 0x7f) << 8) | data[offset + 1], offset + 2) if first & 0x80 else (first, offset + 1)
    first = u16(data, offset)
    return (((first & 0x7fff) << 16) | u16(data, offset + 2), offset + 4) if first & 0x8000 else (first, offset + 2)

class StringPool:
    def __init__(self, data):
        self.header_size = u16(data, 2)
        self.count, style_count, self.flags, start, style_start = struct.unpack_from("<5I", data, 8)
        assert self.header_size == 28 and not style_count and not style_start
        self.utf8 = bool(self.flags & 0x100)
        self.offsets = list(struct.unpack_from("<" + "I" * self.count, data, self.header_size))
        self.strings = []
        self.contents = data[start:]
        self.added = bytearray()
        for offset in self.offsets:
            length, pos = read_length(self.contents, offset, 1 if self.utf8 else 2)
            if self.utf8:
                size, pos = read_length(self.contents, pos, 1)
                value = self.contents[pos:pos + size].decode("utf-8", errors="surrogatepass")
            else:
                value = self.contents[pos:pos + length * 2].decode("utf-16le", errors="surrogatepass")
            self.strings.append(value)

    def index(self, value):
        if value in self.strings:
            return self.strings.index(value)
        index = len(self.strings)
        self.strings.append(value)
        self.offsets.append(len(self.contents) + len(self.added))
        if self.utf8:
            value_bytes = value.encode("utf-8")
            assert value.isascii() and len(value_bytes) < 128
            self.added.extend(bytes([len(value), len(value_bytes)]) + value_bytes + b"\0")
        else:
            value_bytes = value.encode("utf-16le")
            self.added.extend(struct.pack("<H", len(value_bytes) // 2) + value_bytes + b"\0\0")
        return index

    def encode(self):
        if not self.added:
            flags = self.flags
        else:
            flags = self.flags & ~1
        start = self.header_size + 4 * len(self.offsets)
        contents = self.contents + self.added
        contents += b"\0" * (-len(contents) % 4)
        return (struct.pack("<HHI5I", STRING_POOL, self.header_size, start + len(contents),
                            len(self.offsets), 0, flags, start, 0)
                + pack32(*self.offsets) + contents)

class Xml:
    def __init__(self, document):
        assert u16(document, 0) == 3
        self.chunks = []
        offset = u16(document, 2)
        while offset < len(document):
            size = u32(document, offset + 4)
            assert size >= 8
            self.chunks.append(document[offset:offset + size])
            offset += size
        assert u16(self.chunks[0], 0) == STRING_POOL
        self.pool = StringPool(self.chunks[0])

    def name(self, chunk):
        return self.pool.strings[u32(chunk, 20)]

    def attr(self, chunk, name):
        attr_start, attr_size, attr_count = struct.unpack_from("<3H", chunk, 24)
        for offset in range(16 + attr_start, 16 + attr_start + attr_size * attr_count, attr_size):
            if self.pool.strings[u32(chunk, offset + 4)] == name:
                raw = u32(chunk, offset + 8)
                return self.pool.strings[raw] if raw != NONE else None
        return None

    def node(self, name, attributes=None, body=b""):
        line = 137
        tag = self.pool.index(name)
        attr_bytes = []
        for key, value in (attributes or {}).items():
            if isinstance(value, bool):
                raw, kind, typed = NONE, 0x12, NONE if value else 0
            else:
                raw = typed = self.pool.index(value)
                kind = STRING
            attr_bytes.append(pack32(self.pool.index(ANDROID), self.pool.index(key), raw)
                              + struct.pack("<HBBI", 8, 0, kind, typed))
        size = 36 + 20 * len(attr_bytes)
        start = struct.pack("<HHI4I6H", START_ELEMENT, 16, size, line, NONE, NONE,
                            tag, 20, 20, len(attr_bytes), 0, 0, 0)
        end = struct.pack("<HHI4I", END_ELEMENT, 16, 24, line, NONE, NONE, tag)
        return start + b"".join(attr_bytes) + body + end

    def encode(self):
        contents = self.pool.encode() + b"".join(self.chunks[1:])
        return struct.pack("<HHI", 3, 8, len(contents) + 8) + contents

def manifest(document):
    xml = Xml(document)
    for index, chunk in enumerate(xml.chunks):
        if u16(chunk, 0) == START_ELEMENT and xml.name(chunk) == "manifest":
            attr_start, attr_size, attr_count = struct.unpack_from("<3H", chunk, 24)
            for offset in range(16 + attr_start, 16 + attr_start + attr_size * attr_count, attr_size):
                if xml.pool.strings[u32(chunk, offset + 4)] == "versionCode":
                    assert u32(chunk, offset + 16) == 2676590
                    xml.chunks[index] = chunk[:offset + 16] + pack32(2676592) + chunk[offset + 20:]
        if u16(chunk, 0) == END_ELEMENT and xml.name(chunk) == "queries":
            assert "name" in xml.pool.strings and "mimeType" in xml.pool.strings
            packages = ("com.pili.vrplayer", "com.pili.vrplayer.std")
            queries = b"".join(xml.node("package", {"name": name}) for name in packages)
            for scheme in (None, "http", "https"):
                attributes = {"mimeType": "video/*"}
                if scheme:
                    attributes["scheme"] = scheme
                queries += xml.node("intent", body=(
                    xml.node("action", {"name": "android.intent.action.VIEW"}) +
                    xml.node("data", attributes)))
            xml.chunks[index] = queries + chunk
        if u16(chunk, 0) == END_ELEMENT and xml.name(chunk) == "application":
            assert "exported" in xml.pool.strings
            action = xml.node("action", {"name": "com.pili.vrplayer.ACTION_PLAYBACK_RESULT"})
            receiver = xml.node("receiver", {
                "name": "com.archos.mediacenter.video.utils.AoLeiProgressReceiver",
                "exported": True,
            }, xml.node("intent-filter", body=action))
            xml.chunks[index] = receiver + chunk
            return xml.encode()
    raise RuntimeError("application element not found")

def preference(document):
    xml = Xml(document)
    for index, chunk in enumerate(xml.chunks):
        if u16(chunk, 0) == START_ELEMENT and xml.attr(chunk, "key") == "allow_3rd_party_player":
            assert xml.name(chunk) == "CheckBoxPreference"
            end = xml.chunks[index + 1]
            assert u16(end, 0) == END_ELEMENT and xml.name(end) == "CheckBoxPreference"
            tag = pack32(xml.pool.index(ROUTING_PREFERENCE))
            xml.chunks[index] = chunk[:20] + tag + chunk[24:]
            xml.chunks[index + 1] = end[:20] + tag + end[24:]
            return xml.encode()
    raise RuntimeError("playback setting not found")

with (zipfile.ZipFile(WORK / "nova-stock.apk") as stock,

      zipfile.ZipFile(WORK / "nova-unsigned.apk", "w") as out):
    replacements = {
        "classes.dex": (WORK / "nova-dec/build/apk/classes.dex").read_bytes(),
        "AndroidManifest.xml": manifest(stock.read("AndroidManifest.xml")),
        "res/JS.xml": preference(stock.read("res/JS.xml")),
    }
    for item in stock.infolist():
        name = item.filename
        if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC", "/MANIFEST.MF")):
            continue
        out.writestr(item, replacements[name] if name in replacements else stock.read(item))
    out.write(WORK / "nova-patch/dex/classes.dex", "classes4.dex", zipfile.ZIP_DEFLATED)

