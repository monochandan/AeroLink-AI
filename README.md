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
