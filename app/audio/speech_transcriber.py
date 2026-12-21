# integrate standalone speech transcription into the desktop application,
# allowing users to select an audio recording, generate text and
# manually review or correct the transcription
import os
import wave
from pathlib import Path
from time import perf_counter

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

import numpy as np
import torch

from transformers import (
    AutoProcessor,
    AutoModelForSpeechSeq2Seq,
)


class SpeechTranscriber:

    MODEL_ID = "openai/whisper-base"

    def __init__(self):

        self.device = (
            "cuda" if torch.cuda.is_available()
            else "cpu"
        )

        self.processor = None
        self.model = None

    def synchronize(self):

        if self.device == "cuda":
            torch.cuda.synchronize()

    def load_model(self):

        if self.model is not None:
            return

        processor = AutoProcessor.from_pretrained(
            self.MODEL_ID,
            local_files_only=True,
        )

        model = AutoModelForSpeechSeq2Seq.from_pretrained(
            self.MODEL_ID,
            local_files_only=True,
        ).to(self.device)

        model.eval()

        self.processor = processor
        self.model = model

    def transcribe(self, audio_path):

        audio_path = Path(audio_path)

        if not audio_path.is_file():
            raise FileNotFoundError(audio_path)

        with wave.open(str(audio_path), "rb") as audio:

            channels = audio.getnchannels()
            sample_rate = audio.getframerate()
            sample_width = audio.getsampwidth()
            frames = audio.getnframes()

            duration = frames / sample_rate

            if duration <= 0 or duration > 30:
                raise ValueError(
                    "Audio must be between 0 and 30 seconds."
                )

            if sample_width != 2:
                raise ValueError(
                    "Only 16-bit PCM WAV is supported."
                )

            if sample_rate not in (16000, 48000):
                raise ValueError(
                    "Use a 16 kHz or 48 kHz WAV recording."
                )

            raw_audio = audio.readframes(frames)

        samples = np.frombuffer(
            raw_audio,
            dtype="<i2"
        ).astype(np.float32) / 32768.0

        samples = samples.reshape(
            -1, channels
        ).mean(axis=1)

        if sample_rate == 48000:

            samples = samples[
                :len(samples) // 3 * 3
            ]

            samples = samples.reshape(
                -1, 3
            ).mean(axis=1)

        if not samples.size:
            raise ValueError("Empty audio recording.")

        if np.max(np.abs(samples)) < 0.001:
            raise ValueError(
                "Audio recording is nearly silent."
            )

        self.load_model()

        inputs = self.processor(
            samples,
            sampling_rate=16000,
            return_tensors="pt",
            return_attention_mask=True,
        ).to(self.device)

        self.synchronize()
        start = perf_counter()

        with torch.inference_mode():

            output = self.model.generate(
                **inputs,
                language="en",
                task="transcribe",
                do_sample=False,
                max_new_tokens=128,
            )

        self.synchronize()

        elapsed = perf_counter() - start

        transcription = self.processor.batch_decode(
            output,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )[0].strip()

        return {
            "audio": audio_path.name,
            "transcription": transcription,
            "duration_seconds": round(duration, 3),
            "inference_seconds": round(elapsed, 4),
            "device": self.device,
            "review_status": "unverified",
        }
