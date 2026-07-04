#!/usr/bin/env python3
"""
=====================================================================
 METADATA EXTRACTOR (EXIF)
---------------------------------------------------------------------
 A command-line tool that extracts metadata - especially EXIF data -
 from image files (JPEG, TIFF, etc). It reports:

   - Basic file/image info (size, dimensions, format)
   - Camera EXIF details (make, model, date taken, exposure settings)
   - GPS location (converted to decimal coordinates + a Google Maps link)

 Usage examples:
   python metadata_extractor.py photo.jpg
   python metadata_extractor.py photo.jpg --format json
   python metadata_extractor.py sample_images/ --recursive --format both
   python metadata_extractor.py photo.jpg --strip-gps

 PRIVACY NOTE:
   Photos taken on smartphones very often embed the exact GPS location
   where they were taken. Be careful before sharing photos publicly,
   as this can reveal your home address or other sensitive locations.
   Use the --strip-gps option to remove GPS data if needed.
=====================================================================
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extractor import extract_metadata
from PIL import Image

SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".tif", ".tiff", ".png", ".webp")


def find_image_files(path, recursive=False):
    """
    Given a file or folder path, return a list of image file paths to
    process. If `path` is a single file, returns just that file (if
    it looks like a supported image). If it's a folder, walks it
    (recursively if requested) and collects all supported image files.
    """
    if os.path.isfile(path):
        return [path] if path.lower().endswith(SUPPORTED_EXTENSIONS) else []

    matches = []
    if recursive:
        for root, _dirs, files in os.walk(path):
            for f in files:
                if f.lower().endswith(SUPPORTED_EXTENSIONS):
                    matches.append(os.path.join(root, f))
    else:
        for f in sorted(os.listdir(path)):
            full_path = os.path.join(path, f)
            if os.path.isfile(full_path) and f.lower().endswith(SUPPORTED_EXTENSIONS):
                matches.append(full_path)

    return sorted(matches)


def print_summary(image_path, metadata, verbose=True):
    """Pretty-print a single image's extracted metadata to the console."""
    file_info = metadata["file_info"]
    exif = metadata["exif"]

    print("=" * 65)
    print(f" File: {image_path}")
    print("=" * 65)
    print(f"  Format       : {file_info['format']}")
    print(f"  Dimensions   : {file_info['width']} x {file_info['height']} "
          f"({file_info['megapixels']} MP)")
    print(f"  File size    : {file_info['file_size_kb']} KB")

    if not metadata["has_exif"]:
        print("  EXIF data    : None found (this image has no embedded EXIF metadata)")
        print()
        return

    # Print a curated set of the most commonly useful EXIF fields, if present
    interesting_fields = [
        ("Make", "Camera Make"),
        ("Model", "Camera Model"),
        ("LensModel", "Lens"),
        ("DateTimeOriginal", "Date Taken"),
        ("ExposureTime", "Exposure Time"),
        ("FNumber", "Aperture (f-number)"),
        ("ISOSpeedRatings", "ISO"),
        ("Software", "Software"),
        ("Orientation", "Orientation"),
    ]

    print("  --- EXIF Details ---")
    for key, label in interesting_fields:
        if key in exif:
            print(f"  {label:<20}: {exif[key]}")

    if "GPSCoordinates" in exif:
        gps = exif["GPSCoordinates"]
        print("  --- GPS Location ---")
        print(f"  Latitude            : {gps['latitude']}")
        print(f"  Longitude           : {gps['longitude']}")
        print(f"  Google Maps link    : {gps['google_maps_link']}")

    if verbose:
        # Show any remaining EXIF fields not already covered above
        shown_keys = {k for k, _ in interesting_fields} | {"GPSCoordinates"}
        internal_keys = {"ExifOffset", "GPSInfo"}  # internal pointers, not useful to display
        remaining = {
            k: v for k, v in exif.items()
            if k not in shown_keys and k not in internal_keys
        }
        if remaining:
            print("  --- Other EXIF Fields ---")
            for key, value in remaining.items():
                print(f"  {key:<20}: {value}")

    print()


def strip_gps_and_save(image_path, output_path):
    """
    Save a copy of the image with all EXIF data removed (a simple,
    reliable way to strip GPS/location data before sharing a photo).
    Re-saving via a fresh copy of the pixel data, without passing along
    the original `exif=` bytes, is enough to drop all embedded metadata.
    """
    with Image.open(image_path) as img:
        clean_img = img.copy()
        clean_img.save(output_path)  # No exif= argument -> metadata is dropped


def save_json_report(results, output_path):
    """Save all extracted metadata (for every image processed) as one JSON file."""
    report = {
        "generated_at": datetime.now().isoformat(),
        "total_images": len(results),
        "images": results,
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"[i] JSON report saved to: {output_path}")


def save_csv_report(results, output_path):
    """
    Save a flattened CSV summary of all processed images (one row per
    image, with the most common fields as columns). Full nested EXIF
    detail is best viewed in the JSON report; the CSV is meant for a
    quick spreadsheet-friendly overview.
    """
    fieldnames = [
        "file_name", "format", "width", "height", "file_size_kb",
        "has_exif", "camera_make", "camera_model", "date_taken",
        "latitude", "longitude",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for entry in results:
            file_info = entry["file_info"]
            exif = entry["exif"]
            gps = exif.get("GPSCoordinates", {})

            writer.writerow({
                "file_name": file_info["file_name"],
                "format": file_info["format"],
                "width": file_info["width"],
                "height": file_info["height"],
                "file_size_kb": file_info["file_size_kb"],
                "has_exif": entry["has_exif"],
                "camera_make": exif.get("Make", ""),
                "camera_model": exif.get("Model", ""),
                "date_taken": exif.get("DateTimeOriginal", ""),
                "latitude": gps.get("latitude", ""),
                "longitude": gps.get("longitude", ""),
            })

    print(f"[i] CSV report saved to: {output_path}")


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Extract EXIF and file metadata from image(s)."
    )
    parser.add_argument(
        "path",
        help="Path to a single image file, or a folder of images."
    )
    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="If path is a folder, search it recursively for images."
    )
    parser.add_argument(
        "--format",
        choices=["console", "json", "csv", "both"],
        default="console",
        help="Output format. 'console' just prints results (default). "
             "'json'/'csv'/'both' also save a report file."
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory to save report files into (default: ./output)."
    )
    parser.add_argument(
        "--strip-gps",
        action="store_true",
        help="Save a copy of each image with ALL EXIF data removed, "
             "into an 'output/stripped/' subfolder."
    )
    return parser.parse_args()


def main():
    args = parse_arguments()

    if not os.path.exists(args.path):
        print(f"[!] Error: path does not exist: {args.path}")
        sys.exit(1)

    image_files = find_image_files(args.path, recursive=args.recursive)

    if not image_files:
        print(f"[!] No supported image files found in: {args.path}")
        print(f"    Supported extensions: {', '.join(SUPPORTED_EXTENSIONS)}")
        sys.exit(1)

    print(f"[*] Found {len(image_files)} image(s) to process.\n")

    results = []
    for image_path in image_files:
        try:
            metadata = extract_metadata(image_path)
        except Exception as e:
            print(f"[!] Could not process '{image_path}': {e}")
            continue

        print_summary(image_path, metadata)
        results.append(metadata)

        if args.strip_gps:
            stripped_dir = os.path.join(args.output_dir, "stripped")
            os.makedirs(stripped_dir, exist_ok=True)
            stripped_path = os.path.join(stripped_dir, os.path.basename(image_path))
            strip_gps_and_save(image_path, stripped_path)
            print(f"[i] EXIF-stripped copy saved to: {stripped_path}\n")

    if args.format in ("json", "both", "csv"):
        os.makedirs(args.output_dir, exist_ok=True)

    if args.format in ("json", "both"):
        save_json_report(results, os.path.join(args.output_dir, "metadata_report.json"))

    if args.format in ("csv", "both"):
        save_csv_report(results, os.path.join(args.output_dir, "metadata_report.csv"))

    print(f"\n✅ Done. Processed {len(results)}/{len(image_files)} image(s) successfully.")


if __name__ == "__main__":
    main()
