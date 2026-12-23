"""Local microphone recording for speech dictation."""

from pathlib import Path
from datetime import datetime
from uuid import uuid4
import wave

import numpy as np
import sounddevice as sd


class MicrophoneRecorder:

    SAMPLE_RATE = 48000
    CHANNELS = 2
    MAX_DURATION = 30
    MIN_DURATION = 0.5

    def __init__(self, output_directory):

        self.output_directory = Path(output_directory)

    def find_microphone(self):

        for index, device in enumerate(sd.query_devices()):

            hostapi = sd.query_hostapis(
                device["hostapi"]
            )["name"]

            if (
                "C922" in device["name"]
                and "WASAPI" in hostapi
                and device["max_input_channels"] >= 2
            ):

                sd.check_input_settings(
                    device=index,
                    channels=self.CHANNELS,
                    dtype="int16",
                    samplerate=self.SAMPLE_RATE,
                )

                return index

        raise RuntimeError(
            "Compatible C922 microphone not found."
        )

    def record_sample(self, duration=5):

        if not self.MIN_DURATION <= duration <= self.MAX_DURATION:
            raise ValueError(
                "Recording duration must be 0.5-30 seconds."
            )

        device_id = self.find_microphone()

        frames = int(duration * self.SAMPLE_RATE)

        recording = np.empty(
            (frames, self.CHANNELS),
            dtype=np.int16,
        )

        with sd.InputStream(
            device=device_id,
            samplerate=self.SAMPLE_RATE,
            channels=self.CHANNELS,
            dtype="int16",
        ) as stream:

            recording[:], overflowed = stream.read(frames)

        if overflowed:
            raise RuntimeError(
                "Audio input overflow detected."
            )

        normalized = (
            recording.astype(np.float32) / 32768.0
        )

        peak = float(np.max(np.abs(normalized)))

        if peak < 0.001:
            raise ValueError(
                "Recording contains insufficient audio."
            )

        rms = float(
            np.sqrt(np.mean(normalized ** 2))
        )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        filename = (
            f"dictation_{timestamp}_"
            f"{uuid4().hex[:8]}.wav"
        )

        output = self.output_directory / filename

        with wave.open(str(output), "wb") as file:

            file.setnchannels(self.CHANNELS)
            file.setsampwidth(2)
            file.setframerate(self.SAMPLE_RATE)
            file.writeframes(recording.tobytes())

        return {
            "audio_path": str(output),
            "duration_seconds": len(recording) / self.SAMPLE_RATE,
            "sample_rate": self.SAMPLE_RATE,
            "channels": self.CHANNELS,
            "peak": round(peak, 6),
            "rms": round(rms, 6),
            "file_size_bytes": output.stat().st_size,
        }