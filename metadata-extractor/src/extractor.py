"""
=====================================================================
 EXTRACTOR - Core metadata / EXIF extraction logic
---------------------------------------------------------------------
 This module contains all the logic needed to open an image file and
 pull out two kinds of information:

   1. Basic file/image properties (format, dimensions, mode, file size)
      - available for every image, EXIF or not.
   2. EXIF metadata (camera make/model, date taken, exposure settings,
      GPS coordinates, etc.) - only available if the image actually
      has EXIF data embedded (most JPEGs from real cameras/phones do;
      screenshots and web-optimized images usually don't).

 Uses Pillow (PIL) for both image inspection and EXIF tag decoding.
=====================================================================
"""

import os
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


def get_file_info(image_path):
    """
    Gather basic, always-available information about the image file
    itself (independent of whether it has EXIF data).
    """
    file_stats = os.stat(image_path)

    with Image.open(image_path) as img:
        info = {
            "file_name": os.path.basename(image_path),
            "file_size_bytes": file_stats.st_size,
            "file_size_kb": round(file_stats.st_size / 1024, 2),
            "format": img.format,          # e.g. "JPEG", "PNG"
            "mode": img.mode,               # e.g. "RGB", "RGBA"
            "width": img.width,
            "height": img.height,
            "megapixels": round((img.width * img.height) / 1_000_000, 2),
        }
    return info


def _convert_value(value, tag_name=None):
    """
    Some EXIF values come back as special types (e.g. IFDRational,
    bytes) that aren't directly JSON/CSV friendly. This function
    converts them into plain, human-readable Python types.

    Most rationals (ISO, Orientation, XResolution, etc.) are converted
    to a plain int or float. ExposureTime is a special case: by
    photography convention it's kept as a "1/500" style fraction
    string, since that's far more meaningful to a human reader than
    the equivalent decimal (0.002).
    """
    if hasattr(value, "numerator") and hasattr(value, "denominator"):
        numerator, denominator = value.numerator, value.denominator

        if tag_name == "ExposureTime":
            return f"{numerator}/{denominator}"

        if denominator == 0:
            return 0
        if numerator % denominator == 0:
            return numerator // denominator  # Clean whole number, e.g. ISO 200
        return round(numerator / denominator, 4)  # e.g. FNumber 4.0

    # Raw byte strings (some EXIF fields are stored as bytes) are
    # decoded where possible, otherwise left as a repr for safety.
    if isinstance(value, bytes):
        try:
            return value.decode(errors="ignore").strip("\x00").strip()
        except Exception:
            return repr(value)

    # Tuples/lists of rationals (e.g. GPS coordinates) get each
    # element converted recursively.
    if isinstance(value, (tuple, list)):
        return [_convert_value(v) for v in value]

    return value


def _dms_to_decimal(dms, ref):
    """
    Convert a GPS coordinate from EXIF's (degrees, minutes, seconds)
    format into a single decimal-degree float, which is far easier
    to plot on a map or feed into other tools.

    dms : a tuple of 3 rational numbers -> (degrees, minutes, seconds)
    ref : the reference direction, one of "N", "S", "E", "W"
    """
    degrees, minutes, seconds = [float(v.numerator) / float(v.denominator) for v in dms]
    decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)

    # South and West coordinates are negative in standard decimal notation
    if ref in ("S", "W"):
        decimal = -decimal

    return round(decimal, 6)


def get_gps_data(exif_data):
    """
    Extract and convert GPS information from a raw EXIF GPSInfo block,
    if present. Returns a dict with decimal latitude/longitude (plus a
    ready-to-use Google Maps link), or None if no GPS data exists.
    """
    gps_info = exif_data.get("GPSInfo")
    if not gps_info:
        return None

    # The raw GPSInfo dict uses numeric keys; map them to readable names
    gps_tags = {GPSTAGS.get(key, key): value for key, value in gps_info.items()}

    lat = gps_tags.get("GPSLatitude")
    lat_ref = gps_tags.get("GPSLatitudeRef")
    lon = gps_tags.get("GPSLongitude")
    lon_ref = gps_tags.get("GPSLongitudeRef")

    if not (lat and lat_ref and lon and lon_ref):
        return None

    latitude = _dms_to_decimal(lat, lat_ref)
    longitude = _dms_to_decimal(lon, lon_ref)

    return {
        "latitude": latitude,
        "longitude": longitude,
        "google_maps_link": f"https://www.google.com/maps?q={latitude},{longitude}",
    }


def get_exif_data(image_path):
    """
    Open an image and extract all readable EXIF tags as a clean
    dictionary of {tag_name: value}. Also extracts and decodes GPS
    coordinates separately (if present) into decimal lat/lon.

    Returns an empty dict if the image has no EXIF data at all.
    """
    with Image.open(image_path) as img:
        raw_exif = img.getexif()

        if not raw_exif:
            return {}

        exif_data = {}
        for tag_id, value in raw_exif.items():
            tag_name = TAGS.get(tag_id, tag_id)
            exif_data[tag_name] = value

        # Also merge in the "Exif IFD" sub-block, which holds
        # camera-specific fields like FNumber, ISO, exposure time, etc.
        # (Not all Pillow versions expose this the same way, so this
        # is handled defensively.)
        try:
            exif_ifd = raw_exif.get_ifd(0x8769)  # 0x8769 = Exif IFD pointer tag
            for tag_id, value in exif_ifd.items():
                tag_name = TAGS.get(tag_id, tag_id)
                exif_data[tag_name] = value
        except Exception:
            pass

        # Extract GPSInfo sub-block too, so get_gps_data() can use it
        try:
            gps_ifd = raw_exif.get_ifd(0x8825)  # 0x8825 = GPS IFD pointer tag
            if gps_ifd:
                exif_data["GPSInfo"] = gps_ifd
        except Exception:
            pass

    # Clean up all values into JSON/CSV-friendly types (tag name is passed
    # through so ExposureTime can be special-cased as a fraction string)
    cleaned = {
        k: _convert_value(v, tag_name=k)
        for k, v in exif_data.items() if k != "GPSInfo"
    }

    # FNumber reads more naturally in its conventional "f/4.0" form
    if "FNumber" in cleaned:
        cleaned["FNumber"] = f"f/{cleaned['FNumber']}"

    # Add human-friendly GPS coordinates (if available) as their own section
    gps_result = get_gps_data(exif_data)
    if gps_result:
        cleaned["GPSCoordinates"] = gps_result

    return cleaned


def extract_metadata(image_path):
    """
    Main entry point used by the CLI: combines basic file info with
    EXIF metadata into a single result dictionary for one image.
    """
    result = {
        "file_info": get_file_info(image_path),
        "exif": get_exif_data(image_path),
    }
    result["has_exif"] = bool(result["exif"])
    return result
