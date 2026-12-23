# AeroLink AI - V0.5

## Project Overview

AeroLink AI is an early-stage desktop research prototype
exploring AI-assisted human-computer interaction,
offline visual analysis, speech transcription,
and human-reviewed information processing.

The application provides a controlled environment
for reviewing prerecorded civilian emergency-response
footage and evaluating independent AI research tools.

The current implementation does not control drones,
robots, or other external equipment.

## Research Objectives

- Explore accessible human-computer interaction.
- Evaluate locally executed AI models.
- Investigate visual information processing.
- Evaluate offline speech transcription.
- Support human review and correction of AI outputs.
- Measure experimental model performance.
- Establish a modular research software foundation.

## Current Features

### Video Review

- Local MP4 video selection and playback.
- Play, pause, restart, and loop controls.
- Video progress and timestamp display.
- Simultaneous video playback and webcam preview.
- Optimized Windows camera initialization using DirectShow.
- Application event logging.

### Scene Review and Annotation

- Timestamped manual observations.
- Local observation persistence.
- Video frame capture.
- Saved observation review.

### AI Photograph Review

- Local photograph selection.
- JPEG, PNG, and WebP validation.
- File size and image dimension validation.
- EXIF orientation normalization.
- Offline AI-generated photograph descriptions.
- CUDA-accelerated inference when available.
- Editable AI-generated descriptions.

### Experimental Image Quality Assessment

- Image resolution assessment.
- Brightness and contrast measurements.
- Edge-detail assessment using Laplacian variance.
- Dark and bright pixel distribution.
- Experimental image quality advisories.

These measurements are research indicators and
do not establish operational suitability.

### Human-Reviewed AI Evaluation

- Original and corrected caption preservation.
- Human correctness ratings.
- Human completeness ratings.
- Reviewer comments.
- Local evaluation history.
- Model and inference metadata preservation.

### AI Speech Transcription

- Local prerecorded WAV transcription.
- Explicit microphone recording.
- Eight-second fixed-duration dictation.
- FFmpeg DirectShow audio capture.
- Offline Whisper inference.
- Automatic transcription after recording.
- Editable transcription output.
- Background processing to maintain UI responsiveness.

The microphone is not continuously recording.

### Research Dashboard

- Evaluation overview.
- Correctness and completeness statistics.
- Caption correction statistics.
- Inference duration measurements.
- Research charts.
- Evaluation history and record inspection.

## AI Models

| Model | Purpose |
| --- | --- |
| Salesforce/blip-image-captioning-base | Ordinary photograph captioning |
| openai/whisper-base | English speech transcription |

Model inference runs locally using cached model files.

Initial model acquisition requires internet access.
Subsequent inference can operate offline when the
required model files are available.

AI outputs remain experimental and require human review.

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming language | Python 3.11 |
| Desktop interface | PySide6 |
| Research visualization | Qt Charts |
| Video processing | OpenCV |
| Image processing | Pillow, NumPy |
| Deep learning | PyTorch |
| GPU acceleration | CUDA 12.8 PyTorch build |
| Model framework | Hugging Face Transformers |
| Speech recognition | Whisper |
| Image captioning | BLIP |
| Audio recording | FFmpeg / DirectShow |
| Local persistence | JSON and local files |
| Version control | Git and GitHub |

## Tested Development Hardware

- Lenovo LOQ laptop.
- NVIDIA GeForce RTX 4060 Laptop GPU.
- 8 GB GPU memory.
- 32 GB system RAM.
- Logitech C922 Pro Stream Webcam.
- Logitech C922 integrated microphone.
- Windows operating system.

This is the tested development configuration,
not an established minimum hardware requirement.

## Project Structure

```text
AeroLink-AI/
|-- main.py
|-- README.md
|-- requirements.txt
|-- requirements-day1.txt
|-- requirements-day2.txt
|-- requirements-day3.txt
|-- requirements-day5.txt
|-- requirements-research.txt
|
|-- app/
|   |-- audio/
|   |   |-- ffmpeg_recorder.py
|   |   |-- microphone_recorder.py
|   |   `-- speech_transcriber.py
|   |
|   |-- core/
|   |   |-- annotation_store.py
|   |   |-- caption_review_store.py
|   |   `-- research_statistics.py
|   |
|   |-- interaction/
|   |
|   |-- ui/
|   |   |-- annotation_panel.py
|   |   |-- caption_panel.py
|   |   |-- caption_review_dialog.py
|   |   |-- image_quality_widget.py
|   |   |-- image_quality_worker.py
|   |   |-- research_charts_widget.py
|   |   |-- research_dashboard.py
|   |   |-- research_table_widget.py
|   |   |-- transcription_panel.py
|   |   |-- video_player.py
|   |   `-- webcam_preview.py
|   |
|   `-- vision/
|       |-- image_captioner.py
|       |-- image_quality.py
|       `-- image_validator.py
|
|-- assets/
|   |-- annotations/
|   |-- captures/
|   |-- icons/
|   |-- research_audio/
|   |-- research_images/
|   |-- research_models/
|   |-- research_results/
|   `-- videos/
|
|-- tests/
|-- docs/
|-- .venv/
`-- .venv-research/
```

Some local directories and private research assets
are intentionally excluded from version control.

The interaction directory is reserved for future
research and does not contain implemented interaction
recognition modules.

## Python Environments

### Main Application Environment

Directory:

```text
.venv/
```

Python version tested: 3.11.9.

The latest dependency snapshot is:

```text
requirements-day5.txt
```

Selected tested dependencies:

- PySide6 6.12.1
- OpenCV 5.1.0.95
- NumPy 2.4.6
- Pillow 13.0.0
- PyTorch 2.11.0+cu128
- Torchvision 0.26.0+cu128
- Transformers 5.27.1
- Sounddevice 0.5.6

The dependency snapshot documents the existing
development environment.

Recreating it requires compatible package sources,
including the appropriate PyTorch CUDA package index.
A clean installation on another computer has not
yet been validated.

### Isolated Research Environment

Directory:

```text
.venv-research/
```

Dependency snapshot:

```text
requirements-research.txt
```

This environment supports isolated experimental
research dependencies, including MediaPipe.

It is not required for the currently implemented
desktop application features.

## External Audio Dependency

The validated microphone backend uses FFmpeg.

Tested version:

```text
FFmpeg 9.1 Full Build
```

Windows installation example:

```powershell
winget install --id Gyan.FFmpeg --exact --source winget
```

Verify installation:

```powershell
ffmpeg -version
ffprobe -version
```

Verify Python executable discovery:

```powershell
& .\.venv\Scripts\python.exe -c "import shutil; print(shutil.which('ffmpeg'))"
```

The application requires FFmpeg to be available
through the current process PATH.

The tested recording device is the Logitech C922.
Other recording devices may require configuration.

The previous sounddevice recording implementation
is retained for research and rollback purposes.

## Running the Application

From the project root, using the existing configured
Python environment:

```powershell
& .\.venv\Scripts\python.exe main.py
```

Prerequisites:

- Configured Python application environment.
- Locally cached AI models.
- Local demonstration assets.
- FFmpeg available in PATH for microphone recording.
- Compatible webcam and microphone hardware.

## Automated Testing

The current validated automated test inventory is:

| Test module | Tests |
| --- | ---: |
| Image validator | 12 |
| Image captioner integration | 5 |
| Caption review store | 20 |
| Image quality analyzer | 24 |
| Research statistics | 30 |
| FFmpeg recorder | 12 |
| Total | 103 |

Run the targeted automated regression suite:

```powershell
$modules = @(
    "test_image_validator.py",
    "test_image_captioner_integration.py",
    "test_caption_review_store.py",
    "test_image_quality.py",
    "test_research_statistics.py",
    "test_ffmpeg_recorder.py"
)

foreach ($module in $modules) {
    & .\.venv\Scripts\python.exe -m unittest discover `
        -s tests -p $module -v

    if ($LASTEXITCODE -ne 0) {
        throw "Regression failed: $module"
    }
}
```

Do not use unrestricted test discovery until the
standalone diagnostic scripts have been separated
or protected against import-time execution.

Some older diagnostic scripts can initialize
hardware or load AI models when imported.

## Validation Status

At development checkpoint 61a8508:

- Automated regression: 103 of 103 tests passed.
- Desktop speech transcription: 13 of 13 checks passed.
- Full application acceptance: 21 of 21 checks passed.
- Python dependency integrity verified.
- Application compilation verified.
- FFmpeg executable discovery verified.
- Private audio tracking check passed.

These results describe the tested development
environment and are not production certification.

## Local Data and Privacy

The current application uses local files for:

- Video annotations.
- Captured video frames.
- Research photographs.
- Audio recordings.
- Human-reviewed caption evaluations.
- Experimental research results.

Private research assets and local development
documentation are excluded through Git ignore rules.

Git exclusion is not encryption or a complete
data protection mechanism.

Users must manage local access permissions,
retention, backups, and appropriate consent.

## Known Limitations

- Experimental research prototype.
- AI-generated descriptions can contain errors.
- Speech transcription can contain errors.
- Microphone recording currently uses eight-second
  fixed-duration dictation.
- Hold-and-release recording is not implemented.
- FFmpeg is an external system dependency.
- Audio device compatibility requires further testing.
- Clean installation on other computers is unverified.
- Automated test discovery requires organization.
- No validated emergency decision-making capability.
- No implemented eye-gaze or gesture recognition.
- No external equipment control.
- No autonomous operational functionality.

## Development History

### Day 1

Desktop application foundation, local video playback,
webcam preview, and camera initialization optimization.

### Day 2

Timestamped observations, frame capture,
and local annotation review.

### Day 3

Offline BLIP photograph captioning,
CUDA validation, and inference benchmarking.

### Day 4

Offline photograph review, Whisper transcription,
and desktop research tool integration.

### Day 5

Photograph validation, human-reviewed evaluation,
experimental image quality assessment,
research dashboard, and FFmpeg microphone recording.

## Development Status

Version: V0.5 research development prototype.

Development branch:

```text
day5-accessibility-development
```

Validated functional baseline:

```text
61a8508
```

Further development will focus on research software
usability, human-reviewed output export,
test organization, and reproducible documentation.

AeroLink AI is not a production-ready,
safety-certified, or autonomous operational system.


---

## V0.5 Final Development Baseline

This section supersedes earlier test counts, diagnostic
locations and regression instructions in this document.

### Research Evaluation Export

The Research Dashboard supports explicit user-initiated
export of saved human-reviewed photograph evaluations.

Supported formats:

- JSON: evaluation records, metadata and descriptive statistics.
- CSV: 15 columns, including a research limitations disclaimer.
- TXT: descriptive research summary.

Export safeguards:

- Original and corrected captions are preserved.
- Only validated human-reviewed evaluations are exported.
- Original evaluation history is not modified.
- Empty or invalid evaluation collections are rejected.
- Raw photographs and audio recordings are excluded.
- Structured photograph paths are reduced to filenames.
- CSV formula-prefix protection is applied.
- Unicode text is preserved.
- Existing destination files are not overwritten.
- Temporary files are cleaned up following publication attempts.
- The user explicitly confirms export and selects a destination.

Default export directory:

`assets/research_results/exports/`

Exports in this directory are excluded from Git.

Free-text captions, comments and filenames may contain personal
information. Exported records are not automatically anonymized.

CSV protections reduce formula injection risks but cannot
guarantee identical behavior in every spreadsheet application.

Export publication requires filesystem support for hard links.

### Automated Regression

Run the complete automated regression suite from the project root:

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Validated automated test inventory:

| Test module | Tests |
|---|---:|
| test_image_validator.py | 12 |
| test_image_captioner_integration.py | 5 |
| test_caption_review_store.py | 20 |
| test_image_quality.py | 24 |
| test_research_statistics.py | 30 |
| test_ffmpeg_recorder.py | 12 |
| test_research_exporter.py | 38 |
| Total | 141 |

Latest consolidated regression:

- Tests passed: 141/141
- Failures: 0
- Errors: 0
- Skipped: 0
- Standalone diagnostic imports: 0

### Diagnostic Utilities

Standalone diagnostic scripts are separated from automated
regression tests.

```text
diagnostics/
    benchmark_blip.py
    test_blip.py
    test_microphone.py
    test_webcam.py
    test_whisper.py
    validate_research_images.py
```

All six diagnostic modules have passed safe-import validation.

Importing these modules does not initialize external AI or
hardware packages, modify environment variables, or execute
their main functions.

Run diagnostics explicitly when required.

Example commands:

```powershell
& .\.venv\Scripts\python.exe diagnostics/test_webcam.py

& .\.venv\Scripts\python.exe diagnostics/test_blip.py

& .\.venv\Scripts\python.exe diagnostics/test_whisper.py

& .\.venv\Scripts\python.exe diagnostics/benchmark_blip.py

& .\.venv-research\Scripts\python.exe diagnostics/test_microphone.py

& .\.venv-research\Scripts\python.exe diagnostics/validate_research_images.py
```

These utilities may require local research assets, cached model
weights or connected hardware.

The legacy sounddevice microphone diagnostic is retained for
research purposes. The validated desktop dictation workflow
uses FFmpeg DirectShow recording.

Direct diagnostic execution has not yet been revalidated
following relocation and import-time hardening.

### Current Research Limitations

AeroLink AI V0.5 is a civilian research prototype.

- Photograph captions and speech transcriptions require human review.
- Image quality thresholds are experimental.
- Saved ratings are subjective descriptive research results.
- Automated software tests do not establish AI model accuracy.
- Microphone dictation currently uses fixed eight-second recordings.
- Continuous real-time transcription is not implemented.
- External drone or robot control is not implemented.
- Operational emergency-response reliability is not established.

### Development History

STEP 048:
Implemented validated JSON, CSV and TXT research evaluation
exports with privacy and filesystem protections.

Confirmed commit: `72ff652`.

STEP 049:
Separated standalone diagnostics from automated regression tests,
added import-time protections and verified consolidated discovery
of all 141 automated tests.

Both Python environments passed dependency integrity validation.

END OF V0.5 FINAL DEVELOPMENT BASELINE
