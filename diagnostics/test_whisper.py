
import os
import wave
from pathlib import Path
from time import perf_counter





BASE_DIR = Path(__file__).resolve().parents[1]
AUDIO_PATH = BASE_DIR / "assets/research_audio/sample_01.wav"
MODEL_ID = "openai/whisper-base"





def main():

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

    import numpy as np
    import torch

    from transformers import (
        AutoProcessor,
        AutoModelForSpeechSeq2Seq,
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"

    def synchronize():
        if device == "cuda":
            torch.cuda.synchronize()

    print("Device:", device)
    print("Loading cached Whisper model...")

    start = perf_counter()

    processor = AutoProcessor.from_pretrained(
        MODEL_ID,
        local_files_only=True
    )

    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        MODEL_ID,
        local_files_only=True
    ).to(device)

    model.eval()
    synchronize()

    print(f"Model loading time: {perf_counter() - start:.3f}s")

    with wave.open(str(AUDIO_PATH), "rb") as audio:
        channels = audio.getnchannels()
        sample_rate = audio.getframerate()
        sample_width = audio.getsampwidth()
        frames = audio.getnframes()
        raw_audio = audio.readframes(frames)

    if sample_width != 2 or sample_rate != 48000:
        raise RuntimeError("Unexpected audio format.")

    samples = np.frombuffer(
        raw_audio, dtype="<i2"
    ).astype(np.float32) / 32768.0

    samples = samples.reshape(-1, channels).mean(axis=1)

    duration = len(samples) / sample_rate

    # Low-pass averaging and downsampling for this test.
    samples = samples[:len(samples) // 3 * 3]
    samples = samples.reshape(-1, 3).mean(axis=1)

    inputs = processor(
        samples,
        sampling_rate=16000,
        return_tensors="pt",
        return_attention_mask=True
    )

    inputs = inputs.to(device)

    synchronize()
    start = perf_counter()

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            language="en",
            task="transcribe",
            do_sample=False,
            max_new_tokens=128
        )

    synchronize()
    elapsed = perf_counter() - start

    transcription = processor.batch_decode(
        output,
        skip_special_tokens=True
    )[0].strip()

    print("\n===== TRANSCRIPTION RESULTS =====")
    print("Audio:", AUDIO_PATH.name)
    print(f"Audio duration: {duration:.3f}s")
    print("Transcription:", transcription)
    print(f"Inference time: {elapsed:.3f}s")
    print(f"Real-time factor: {elapsed / duration:.3f}")

    if device == "cuda":
        print(
            "Peak GPU memory:",
            round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "MiB"
        )

    if not transcription:
        raise RuntimeError("Empty transcription.")

    print("PASS: Offline transcription completed.")

if __name__ == "__main__":
    main()
