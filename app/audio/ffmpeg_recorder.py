import math
import shutil
import subprocess
import wave

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import numpy as np


class FFmpegRecorder:
    """Local audio recorder for standalone speech dictation."""

    SAMPLE_RATE = 16000
    CHANNELS = 1
    SAMPLE_WIDTH = 2

    MIN_DURATION = 0.5
    MAX_DURATION = 30.0

    DEFAULT_DEVICE = "Mikrofon (C922 Pro Stream Webcam)"

    def __init__(self, output_directory, device_name=None):
        self.output_directory = Path(output_directory)
        self.device_name = device_name or self.DEFAULT_DEVICE

        self.ffmpeg = shutil.which("ffmpeg")

        if not self.ffmpeg:
            raise RuntimeError("FFmpeg is not available in PATH.")

    def record_sample(self, duration=5.0):
        """Record a bounded, explicitly requested audio sample."""

        duration = float(duration)

        if not math.isfinite(duration):
            raise ValueError("Recording duration must be finite.")

        if not self.MIN_DURATION <= duration <= self.MAX_DURATION:
            raise ValueError(
                "Recording duration must be between "
                "0.5 and 30 seconds."
            )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        unique_id = uuid4().hex[:8]

        output_path = self.output_directory / (
            f"ffmpeg_dictation_{timestamp}_{unique_id}.wav"
        )

        command = [
            self.ffmpeg,
            "-hide_banner",
            "-loglevel", "error",
            "-nostdin",
            "-n",
            "-f", "dshow",
            "-i", f"audio={self.device_name}",
            "-t", str(duration),
            "-ac", str(self.CHANNELS),
            "-ar", str(self.SAMPLE_RATE),
            "-c:a", "pcm_s16le",
            str(output_path),
        ]

        try:
            subprocess.run(
                command,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=duration + 15,
                check=True,
                creationflags=getattr(
                    subprocess,
                    "CREATE_NO_WINDOW",
                    0
                )
            )

            return self.validate_recording(output_path)

        except subprocess.CalledProcessError as error:
            output_path.unlink(missing_ok=True)

            raise RuntimeError(
                f"FFmpeg recording failed: {error.stderr}"
            ) from error

        except subprocess.TimeoutExpired as error:
            output_path.unlink(missing_ok=True)

            raise RuntimeError(
                "FFmpeg recording timed out."
            ) from error

        except Exception:
            output_path.unlink(missing_ok=True)
            raise

    def validate_recording(self, audio_path):
        """Validate WAV structure and basic signal properties."""

        audio_path = Path(audio_path)

        if not audio_path.is_file():
            raise FileNotFoundError(audio_path)

        with wave.open(str(audio_path), "rb") as audio:
            rate = audio.getframerate()
            channels = audio.getnchannels()
            width = audio.getsampwidth()
            frames = audio.getnframes()

            if rate != self.SAMPLE_RATE:
                raise ValueError("Unexpected sample rate.")

            if channels != self.CHANNELS:
                raise ValueError("Unexpected channel count.")

            if width != self.SAMPLE_WIDTH:
                raise ValueError("Unexpected sample width.")

            duration = frames / rate

            if not self.MIN_DURATION <= duration <= self.MAX_DURATION:
                raise ValueError("Invalid recorded audio duration.")

            raw_audio = audio.readframes(frames)

        expected_bytes = frames * channels * width

        if len(raw_audio) != expected_bytes:
            raise ValueError("Incomplete audio recording.")

        samples = np.frombuffer(
            raw_audio,
            dtype="<i2"
        ).astype(np.float32) / 32768.0

        if samples.size == 0:
            raise ValueError("Empty audio recording.")

        peak = float(np.max(np.abs(samples)))
        rms = float(np.sqrt(np.mean(samples ** 2)))

        if peak < 0.001:
            raise ValueError("Recording contains insufficient signal.")

        return {
            "audio_path": str(audio_path),
            "backend": "ffmpeg_directshow",
            "device_name": self.device_name,
            "duration_seconds": round(duration, 4),
            "sample_rate": rate,
            "channels": channels,
            "bit_depth": width * 8,
            "peak": round(peak, 6),
            "rms": round(rms, 6),
            "file_size_bytes": audio_path.stat().st_size,
            "validation_status": "passed",
        }
