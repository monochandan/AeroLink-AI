
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QTextEdit,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
)


class TranscriptionWorker(QThread):

    completed = Signal(dict)
    failed = Signal(str)

    def __init__(self, transcriber, audio_path, parent=None):
        super().__init__(parent)

        self.transcriber = transcriber
        self.audio_path = audio_path

    def run(self):

        try:
            result = self.transcriber.transcribe(
                self.audio_path
            )

            self.completed.emit(result)

        except Exception as error:
            self.failed.emit(str(error))



class DictationWorker(QThread):

    completed = Signal(dict)
    failed = Signal(str)

    def run(self):
        try:
            from app.audio.ffmpeg_recorder import FFmpegRecorder

            directory = (
                Path(__file__).resolve().parents[2]
                / "assets/research_audio/dictation"
            )

            recorder = FFmpegRecorder(directory)
            result = recorder.record_sample(duration=8)
            self.completed.emit(result)

        except Exception as error:
            self.failed.emit(str(error))


class TranscriptionPanel(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle(
            "AeroLink AI - Speech Transcription"
        )

        self.resize(800, 500)
        self.setMinimumSize(550, 400)

        self.audio_path = None
        self.transcriber = None
        self.worker = None
        self.dictation_worker = None
        self.dictation_result = None

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("AI Speech Transcription")

        title.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(title)

        notice = QLabel(
            "Offline English speech-to-text. "
            "Record eight seconds of local dictation, allowing "
            "two seconds before speaking, or select a 16-bit PCM WAV file "
            "of up to 30 seconds. "
            "Review the generated text manually."
        )

        notice.setWordWrap(True)
        layout.addWidget(notice)

        self.file_label = QLabel(
            "No audio recording selected."
        )

        self.file_label.setWordWrap(True)
        layout.addWidget(self.file_label)

        controls = QHBoxLayout()

        self.select_button = QPushButton(
            "Select Audio Recording"
        )

        self.transcribe_button = QPushButton(
            "Transcribe Audio"
        )

        self.transcribe_button.setEnabled(False)

        self.dictation_button = QPushButton(
            "Record Dictation (8s)"
        )

        self.dictation_button.clicked.connect(
            self.record_dictation
        )

        controls.addWidget(self.dictation_button)
        controls.addWidget(self.select_button)
        controls.addWidget(self.transcribe_button)
        self.dictation_button.setToolTip(
            "Record eight seconds and automatically transcribe."
        )
        self.select_button.setToolTip(
            "Select an existing local WAV recording."
        )
        self.transcribe_button.setToolTip(
            "Transcribe the selected recording using local AI."
        )

        layout.addLayout(controls)

        layout.addWidget(
            QLabel("AI-generated transcription (editable)")
        )

        self.transcription_text = QTextEdit()
        self.transcription_text.setAccessibleName(
            "Editable AI speech transcription"
        )

        self.transcription_text.setPlaceholderText(
            "The generated transcription will appear here..."
        )

        layout.addWidget(self.transcription_text, 1)

        self.status_label = QLabel("Status: Ready")
        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

        self.close_button = QPushButton("Close")
        layout.addWidget(self.close_button)

        self.select_button.clicked.connect(
            self.select_audio
        )

        self.transcribe_button.clicked.connect(
            self.start_transcription
        )

        self.close_button.clicked.connect(
            self.reject
        )


    def record_dictation(self):

        if self.dictation_worker and self.dictation_worker.isRunning():
            return

        if self.worker and self.worker.isRunning():
            return

        self.dictation_result = None
        self.dictation_button.setEnabled(False)
        self.select_button.setEnabled(False)
        self.transcribe_button.setEnabled(False)
        self.close_button.setEnabled(False)

        self.status_label.setText(
            "Status: Recording for eight seconds. Allow two seconds before speaking..."
        )

        self.dictation_worker = DictationWorker(self)

        self.dictation_worker.completed.connect(
            self.receive_dictation
        )

        self.dictation_worker.failed.connect(
            self.show_error
        )

        self.dictation_worker.finished.connect(
            self.finish_dictation
        )

        self.dictation_worker.start()

    def receive_dictation(self, result):
        self.dictation_result = result

    def finish_dictation(self):

        worker = self.dictation_worker
        self.dictation_worker = None

        if worker is not None:
            worker.deleteLater()

        self.restore_controls()

        if self.dictation_result is None:
            return

        self.audio_path = self.dictation_result["audio_path"]

        self.file_label.setText(
            f"Recorded: {Path(self.audio_path).name}"
        )

        self.dictation_result = None
        self.start_transcription()


    def select_audio(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Audio Recording",
            str(Path.home()),
            "WAV Audio (*.wav)"
        )

        if not path:
            return

        self.audio_path = path

        self.file_label.setText(
            f"Selected: {Path(path).name}"
        )

        self.transcription_text.clear()

        self.transcribe_button.setEnabled(True)

        self.status_label.setText(
            "Status: Ready to transcribe"
        )

    def start_transcription(self):

        if not self.audio_path:
            return

        if self.worker and self.worker.isRunning():
            return

        try:

            if self.transcriber is None:

                from app.audio.speech_transcriber import (
                    SpeechTranscriber
                )

                self.transcriber = SpeechTranscriber()

        except Exception as error:

            self.status_label.setText(
                f"Error: {error}"
            )

            return

        self.dictation_button.setEnabled(False)
        self.select_button.setEnabled(False)
        self.transcribe_button.setEnabled(False)
        self.close_button.setEnabled(False)

        self.transcription_text.clear()

        self.status_label.setText(
            "Status: Transcribing audio..."
        )

        self.worker = TranscriptionWorker(
            self.transcriber,
            self.audio_path,
            self
        )

        self.worker.completed.connect(
            self.show_result
        )

        self.worker.failed.connect(
            self.show_error
        )

        self.worker.finished.connect(
            self.restore_controls
        )

        self.worker.start()

    def show_result(self, result):

        self.transcription_text.setPlainText(
            result["transcription"]
        )

        self.status_label.setText(
            f"Device: {result['device']} | "
            f"Audio: {result['duration_seconds']:.2f}s | "
            f"Inference: {result['inference_seconds']:.3f}s | "
            "Unverified AI draft"
        )

    def show_error(self, message):

        self.status_label.setText(
            f"Error: {message}"
        )

    def restore_controls(self):

        self.dictation_button.setEnabled(True)
        self.select_button.setEnabled(True)
        self.transcribe_button.setEnabled(bool(self.audio_path))
        self.close_button.setEnabled(True)

    def reject(self):

        if self.dictation_worker and self.dictation_worker.isRunning():
            return

        if self.worker and self.worker.isRunning():
            return

        super().reject()

    def closeEvent(self, event):

        if self.dictation_worker and self.dictation_worker.isRunning():
            event.ignore()
            return

        if self.worker and self.worker.isRunning():
            event.ignore()

        else:
            super().closeEvent(event)
