"""
=====================================================================
 GENERATE SAMPLE IMAGES (utility script - not part of the core tool)
---------------------------------------------------------------------
 This helper script generates the sample JPEG images used to
 demonstrate and test the Metadata Extractor. It embeds realistic,
 hand-crafted EXIF metadata (camera make/model, exposure settings,
 and GPS coordinates) into simple placeholder images using piexif.

 Run this once to (re)generate the images in ../sample_images/:
     python3 generate_samples.py

 Requires: pip install Pillow piexif
=====================================================================
"""
import os
import piexif
from PIL import Image

SAMPLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sample_images")


def deg_to_dms_rational(deg_float):
    """Convert a decimal-degree float into EXIF's (deg, min, sec) rational format."""
    deg = int(deg_float)
    minutes_float = (deg_float - deg) * 60
    minutes = int(minutes_float)
    seconds = round((minutes_float - minutes) * 60 * 100)
    return [(deg, 1), (minutes, 1), (seconds, 100)]


def make_sample_image(filename, width, height, color, camera_make, camera_model,
                       lat, lon, date_taken, f_number, exposure_time, iso):
    """Create one placeholder JPEG with embedded camera + GPS EXIF metadata."""
    img = Image.new("RGB", (width, height), color)

    zeroth_ifd = {
        piexif.ImageIFD.Make: camera_make,
        piexif.ImageIFD.Model: camera_model,
        piexif.ImageIFD.Software: "SimpleMetadataExtractor Demo Generator",
        piexif.ImageIFD.Orientation: 1,
        piexif.ImageIFD.XResolution: (72, 1),
        piexif.ImageIFD.YResolution: (72, 1),
    }
    exif_ifd = {
        piexif.ExifIFD.DateTimeOriginal: date_taken,
        piexif.ExifIFD.FNumber: (int(f_number * 10), 10),
        piexif.ExifIFD.ExposureTime: exposure_time,
        piexif.ExifIFD.ISOSpeedRatings: iso,
        piexif.ExifIFD.LensModel: f"{camera_make} Standard Lens 24-70mm",
    }
    gps_ifd = {
        piexif.GPSIFD.GPSLatitudeRef: "N" if lat >= 0 else "S",
        piexif.GPSIFD.GPSLatitude: deg_to_dms_rational(abs(lat)),
        piexif.GPSIFD.GPSLongitudeRef: "E" if lon >= 0 else "W",
        piexif.GPSIFD.GPSLongitude: deg_to_dms_rational(abs(lon)),
    }

    exif_dict = {"0th": zeroth_ifd, "Exif": exif_ifd, "GPS": gps_ifd, "1st": {}, "thumbnail": None}
    exif_bytes = piexif.dump(exif_dict)

    output_path = os.path.join(SAMPLE_DIR, filename)
    img.save(output_path, "jpeg", exif=exif_bytes)
    print(f"Created {output_path}")


if __name__ == "__main__":
    os.makedirs(SAMPLE_DIR, exist_ok=True)

    make_sample_image(
        "vacation_photo.jpg", 800, 600, (135, 206, 235),
        camera_make="Canon", camera_model="Canon EOS R6",
        lat=27.1751, lon=78.0421,  # Taj Mahal, Agra, India
        date_taken="2026:03:15 10:24:31",
        f_number=4.0, exposure_time=(1, 500), iso=200,
    )

    make_sample_image(
        "street_photo.jpg", 1024, 768, (90, 90, 90),
        camera_make="Apple", camera_model="iPhone 15 Pro",
        lat=28.6139, lon=77.2090,  # New Delhi, India
        date_taken="2026:05:02 18:47:09",
        f_number=1.8, exposure_time=(1, 120), iso=400,
    )

    # A plain image with NO EXIF at all, to demonstrate graceful handling
    # of images that simply don't have any metadata embedded.
    Image.new("RGB", (400, 300), (200, 200, 200)).save(
        os.path.join(SAMPLE_DIR, "no_exif_photo.jpg"), "jpeg"
    )
    print(f"Created {os.path.join(SAMPLE_DIR, 'no_exif_photo.jpg')} (no EXIF)")

    print("\nSample images generated successfully.")
