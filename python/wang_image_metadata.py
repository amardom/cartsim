"""Strict readers for original Micro-Manager timing metadata, not inferred cadence."""
import json
import math
import struct
from validate_coculture import require

def tiff_index(header, file_size):
    require(len(header) >= 40 and header[:4] == b"II*\0" and file_size > 0,
            "Expected little-endian classic TIFF header")
    offset = struct.unpack_from("<I", header, 12)[0]
    require(40 <= offset <= len(header) - 8, "Missing Micro-Manager index header")
    magic, slots = struct.unpack_from("<II", header, offset)
    require(magic == 3453623 and 0 < slots <= 1000000
            and offset + 8 + 20 * slots <= len(header), "Invalid/truncated Micro-Manager index")
    rows, seen, reserved = [], set(), False
    for i in range(slots):
        channel, z, frame, position, ifd = struct.unpack_from("<IIIII", header, offset + 8 + 20 * i)
        if ifd == 0:
            require((channel, z, frame, position) == (0, 0, 0, 0), "Nonempty index lacks image offset")
            reserved = True
            continue
        require(not reserved, "Unexpected filled slot after reserved index space")
        require(0 < ifd < file_size and channel == z == position == 0 and frame not in seen,
                "Ambiguous frame index or invalid image offset")
        seen.add(frame)
        rows.append({"frame": frame, "ifd": ifd})
    require(bool(rows), "No recorded image frames")
    return rows

def plane_metadata_location(ifd, file_size):
    require(len(ifd) >= 2, "Missing TIFF directory")
    count = struct.unpack_from("<H", ifd)[0]
    require(0 < count <= 128 and 2 + 12 * count <= len(ifd), "Invalid/truncated TIFF directory")
    tags = [struct.unpack_from("<HHII", ifd, 2 + 12 * i) for i in range(count)]
    found = [t for t in tags if t[0] == 51123]
    require(len(found) == 1, "Missing/duplicate Micro-Manager plane metadata tag")
    _, kind, length, offset = found[0]
    require(kind == 2 and 0 < length <= 50000 and 0 < offset < file_size
            and offset + length <= file_size, "Invalid plane metadata bounds/type")
    return offset, length

def plane_timing(raw, expected_frame):
    value = json.loads(raw.rstrip(b"\0").decode("utf-8"))
    frame, elapsed, exposure = (value[k] for k in ("FrameIndex", "ElapsedTime-ms", "Exposure-ms"))
    require(type(frame) is int and frame == expected_frame and frame >= 0,
            "Original frame identity does not match reconstruction")
    require(type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0
            and type(exposure) in (int, float) and math.isfinite(exposure) and exposure > 0,
            "Invalid original acquisition timing")
    return {"original_plane_index": frame, "elapsed_ms": elapsed, "exposure_ms": exposure,
            "received_time": value.get("ReceivedTime")}

def volume_layout(volume, slices=120, per_burst=6, roi_count=40):
    require(all(type(v) is int and v > 0 for v in (volume, slices, per_burst, roi_count)),
            "Invalid reconstruction layout")
    # Original arrange_data(): a=(i-1)*slice_per_stack+1 (MATLAB one-based).
    return {"first_plane": (volume - 1) * slices, "last_plane": volume * slices - 1,
            "roi": ((volume - 1) // per_burst) % roi_count,
            "burst": (volume - 1) // (per_burst * roi_count),
            "within_burst": (volume - 1) % per_burst}
