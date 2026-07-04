# 🖼️ Metadata Extractor (EXIF)

## Internship Details
| Field           | Details                        |
|-----------------|-----------------------------------|
| **Intern ID**   | CITS 2011                        |
| **Full Name**   | Aditya Chhawal                    |
| **No. of Weeks**| 6 Weeks                           |
| **Project Name**| Metadata Extractor (EXIF)         |

---

## Project Scope
The **Metadata Extractor** is a command-line Python tool that reads image files and extracts
their embedded metadata — most importantly **EXIF data**, the information cameras and
smartphones silently attach to every photo. This includes camera make/model, exposure
settings, the date a photo was taken, and — often overlooked — the **exact GPS coordinates**
of where it was taken.

This project has a genuine security/privacy angle: EXIF GPS data is a well-known source of
accidental privacy leaks (e.g. someone posting a photo online without realizing it reveals
their home address). The tool both demonstrates how to *read* this data and provides a
simple way to *strip* it before sharing a photo.

**Objectives:**
- Understand how metadata is embedded inside image files.
- Learn to use Pillow (PIL) to read and interpret EXIF tags.
- Practice converting raw EXIF GPS data (degrees/minutes/seconds) into standard decimal
  coordinates.
- Build a practical CLI tool with batch-processing and multiple export formats.

**Key Features:**
- ✅ Extracts core file info (format, dimensions, size) for **any** image
- ✅ Extracts EXIF camera details: make, model, lens, date taken, exposure time, aperture, ISO
- ✅ Converts embedded GPS coordinates into decimal lat/long **and** a ready-to-click Google Maps link
- ✅ Batch mode — scan an entire folder (optionally recursively) in one command
- ✅ Exports results to **JSON** (full detail) and/or **CSV** (flat summary)
- ✅ `--strip-gps` option — saves an EXIF-free copy of each image, for safer sharing
- ✅ Gracefully handles images with no EXIF data at all (e.g. screenshots)
- ✅ Fully commented, beginner-friendly source code

**Tech Stack:** Python 3, `Pillow` (PIL), `argparse`, `csv`, `json` (standard library)

> 🔒 **Privacy Note:** Photos taken on smartphones very often embed the exact GPS location
> where they were taken. Think twice before publicly sharing photos with location data
> still attached — use `--strip-gps` if you want to remove it first.

---

## 📁 Project Structure
```
metadata-extractor/
│
├── src/
│   ├── metadata_extractor.py   # CLI entry point (argparse, printing, CSV/JSON export)
│   └── extractor.py            # Core logic: reading EXIF tags, GPS conversion
├── tools/
│   └── generate_samples.py     # Utility script that generated the sample demo images
├── sample_images/              # Demo images used for testing (2 with EXIF+GPS, 1 without)
│   ├── vacation_photo.jpg
│   ├── street_photo.jpg
│   └── no_exif_photo.jpg
├── output/                     # Sample generated reports
│   ├── metadata_report.json
│   ├── metadata_report.csv
│   └── stripped/                # EXIF-free copies produced by --strip-gps
├── screenshots/                # Real terminal output screenshots
├── requirements.txt
└── README.md
```

---

## 🚀 How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Extract metadata from a single image
```bash
python3 src/metadata_extractor.py sample_images/vacation_photo.jpg
```

### 3. Batch-process an entire folder
```bash
python3 src/metadata_extractor.py sample_images/ --format both --output-dir output
```

### 4. Recursively scan subfolders too
```bash
python3 src/metadata_extractor.py my_photos/ --recursive --format json
```

### 5. Strip GPS/EXIF data before sharing a photo
```bash
python3 src/metadata_extractor.py sample_images/vacation_photo.jpg --strip-gps
# -> saves an EXIF-free copy to output/stripped/vacation_photo.jpg
```

### All CLI options
| Flag              | Description                                                          | Default    |
|--------------------|-------------------------------------------------------------------------|------------|
| `path`             | Path to a single image, or a folder of images                          | (required) |
| `-r`, `--recursive`| If `path` is a folder, search it recursively                            | off        |
| `--format`         | `console`, `json`, `csv`, or `both`                                      | `console`  |
| `--output-dir`     | Folder to save report files (and stripped images) into                 | `output`   |
| `--strip-gps`      | Also save an EXIF-free copy of every processed image                    | off        |

---

## 🧠 How It Works (Logic Overview)
1. **Locate images** — the tool accepts either a single file or a folder (optionally
   scanned recursively) and filters for supported extensions (`.jpg`, `.jpeg`, `.tif`,
   `.tiff`, `.png`, `.webp`).
2. **Basic file info** — Pillow opens the image to report its format, dimensions, and
   file size, regardless of whether EXIF data exists.
3. **EXIF extraction** — `img.getexif()` reads the raw EXIF tag dictionary; numeric tag
   IDs are mapped to human-readable names using Pillow's `ExifTags.TAGS` table.
4. **GPS conversion** — GPS coordinates are stored in EXIF as (degrees, minutes, seconds)
   rational numbers. The tool converts these into a single decimal-degree value using:
   `decimal = degrees + minutes/60 + seconds/3600` (negated for South/West).
5. **Report** — results are printed to the console and optionally saved as a structured
   JSON report (full nested detail) and/or a flat CSV summary (one row per image).
6. **GPS stripping** — `--strip-gps` re-saves each image via a fresh in-memory copy
   without re-attaching the original EXIF bytes, which reliably removes all metadata.

---

## 📸 Screenshots / Output

### 1. CLI Help Menu
![Help Output](screenshots/01_help_output.png)

### 2. Extracting Metadata from a Photo with GPS + Camera EXIF
![Single Image With EXIF](screenshots/02_single_image_with_exif.png)

### 3. Handling an Image With No EXIF Data
![No EXIF Case](screenshots/03_no_exif_case.png)

### 4. Batch Scan of a Folder (with --strip-gps)
![Batch Scan Output](screenshots/04_batch_scan_output.png)

### 5. Generated JSON Report (excerpt)
![JSON Report](screenshots/05_json_report.png)

*(The sample images were generated locally with realistic embedded EXIF data — including
camera details and real-world GPS coordinates — using `tools/generate_samples.py`, so that
this project can be fully tested and demonstrated without needing to source real personal
photos.)*

---

## ⚠️ Known Limitations
- Only reads EXIF metadata; it does not read other metadata standards like IPTC or XMP
  (common in professionally edited photos), which would require an additional library.
- GPS altitude, direction/heading, and timestamp sub-fields are not extracted — only
  latitude/longitude, to keep the tool focused and simple.
- `--strip-gps` removes **all** EXIF data (not just GPS) for reliability and simplicity;
  this is called out clearly in the tool's help text and this README.

## 🔮 Possible Future Enhancements
- Add IPTC/XMP metadata support (useful for photos edited in tools like Lightroom/Photoshop).
- Add a `--map` option that plots all GPS-tagged photos from a batch scan on an interactive map.
- Add an option to strip *only* GPS tags while preserving other EXIF fields.
- Add a simple web UI (e.g. with Flask) for drag-and-drop metadata inspection.
- Support extracting metadata from video files (e.g. MP4/MOV creation date, GPS, device info).

---

## 📄 License
This project was created for internship/educational purposes and is free to use and modify.
