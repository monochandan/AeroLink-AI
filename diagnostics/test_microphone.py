# It records five seconds of ordinary speech, saves a local WAV file and reports basic audio signal statistics.
from pathlib import Path
import wave



BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "assets/research_audio"

DEVICE_ID = 12
SAMPLE_RATE = 48000
CHANNELS = 2
DURATION = 5


def main():
    import numpy as np
    import sounddevice as sd

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    device = sd.query_devices(DEVICE_ID)

    print("Microphone:", device["name"])
    print("Sample rate:", SAMPLE_RATE)
    print("Channels:", CHANNELS)

    sd.check_input_settings(
        device=DEVICE_ID,
        channels=CHANNELS,
        dtype="int16",
        samplerate=SAMPLE_RATE,
    )

    input("\nPress Enter when ready to record...")

    print("Recording for 5 seconds...")

    recording = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        device=DEVICE_ID,
    )

    sd.wait()

    output = OUTPUT_DIR / "sample_01.wav"

    with wave.open(str(output), "wb") as file:
        file.setnchannels(CHANNELS)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(recording.tobytes())

    normalized = recording.astype(np.float64) / 32768.0

    peak = np.max(np.abs(normalized))
    rms = np.sqrt(np.mean(normalized ** 2))
    clipped = np.count_nonzero(
        np.abs(normalized) >= 0.999
    )

    print("\n===== RECORDING RESULTS =====")
    print("Duration:", len(recording) / SAMPLE_RATE)
    print("Audio shape:", recording.shape)
    print(f"Peak amplitude: {peak:.6f}")
    print(f"RMS amplitude: {rms:.6f}")
    print("Near-clipping samples:", clipped)
    print("File size:", output.stat().st_size)
    print("Saved:", output)

    if peak == 0:
        raise RuntimeError("Recording contains only silence.")

    print("PASS: Nonzero audio recording completed.")


if __name__ == "__main__":
    main()
