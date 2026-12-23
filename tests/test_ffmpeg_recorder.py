import tempfile
import unittest
import wave

from pathlib import Path
from unittest.mock import patch

import numpy as np

from app.audio.ffmpeg_recorder import FFmpegRecorder


class TestFFmpegRecorder(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)

        with patch(
            "app.audio.ffmpeg_recorder.shutil.which",
            return_value="ffmpeg.exe"
        ):
            self.recorder = FFmpegRecorder(self.directory)

    def tearDown(self):
        self.temp.cleanup()

    def create_wav(
        self,
        rate=16000,
        channels=1,
        width=2,
        duration=1,
        silence=False
    ):
        path = self.directory / "sample.wav"
        count = int(rate * duration) * channels

        if silence:
            data = np.zeros(count, dtype="<i2")
        else:
            data = (
                np.sin(np.arange(count) * 0.1) * 10000
            ).astype("<i2")

        with wave.open(str(path), "wb") as audio:
            audio.setnchannels(channels)
            audio.setsampwidth(width)
            audio.setframerate(rate)

            if width == 2:
                audio.writeframes(data.tobytes())
            else:
                audio.writeframes(bytes(count * width))

        return path

    def test_valid_recording(self):
        result = self.recorder.validate_recording(
            self.create_wav()
        )
        self.assertEqual(
            result["validation_status"], "passed"
        )
        self.assertEqual(result["sample_rate"], 16000)
        self.assertEqual(result["channels"], 1)
        self.assertEqual(result["bit_depth"], 16)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            self.recorder.validate_recording(
                self.directory / "missing.wav"
            )

    def test_invalid_sample_rate(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(rate=44100)
            )

    def test_invalid_channels(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(channels=2)
            )

    def test_invalid_bit_depth(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(width=1)
            )

    def test_silent_recording(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(silence=True)
            )

    def test_empty_recording(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(duration=0)
            )

    def test_short_recording(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(duration=0.1)
            )

    def test_long_recording(self):
        with self.assertRaises(ValueError):
            self.recorder.validate_recording(
                self.create_wav(duration=31)
            )

    def test_invalid_recording_durations(self):
        for duration in [-1, 0, 0.1, 31, float("nan"), float("inf")]:
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    self.recorder.record_sample(duration)

    def test_ffmpeg_unavailable(self):
        with patch(
            "app.audio.ffmpeg_recorder.shutil.which",
            return_value=None
        ):
            with self.assertRaises(RuntimeError):
                FFmpegRecorder(self.directory)

    def test_custom_device(self):
        with patch(
            "app.audio.ffmpeg_recorder.shutil.which",
            return_value="ffmpeg.exe"
        ):
            recorder = FFmpegRecorder(
                self.directory,
                device_name="Test Microphone"
            )

        self.assertEqual(
            recorder.device_name,
            "Test Microphone"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
