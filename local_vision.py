"""Local vision: non-identifying interaction cues from camera frames.

Ported from the v0.8.0 pack and extended here:

- the frame size cap comes from settings;
- ``analyze_sequence()`` summarises a short burst of frames (presence rate,
  average attention, dominant posture) instead of only single frames;
- nothing is stored: no frame, no embedding, no identity. The result objects
  say so explicitly so a caller cannot mistake this for face recognition.

Frames are analysed in memory and dropped. There is no network call and no
consent-free path.
"""

from dataclasses import dataclass
from enum import Enum
from collections.abc import Callable, Sequence

DEFAULT_MAX_FRAME_BYTES = 4 * 1024 * 1024


class CameraConsentError(PermissionError):
    """Raised when a frame is analysed without explicit camera consent."""


class VisionRuntimeUnavailableError(RuntimeError):
    """Raised when no local vision backend is available."""


class PostureCue(str, Enum):
    ATTENTIVE_FORWARD = "attentive_forward"
    RELAXED_NEUTRAL = "relaxed_neutral"
    TURNED_AWAY = "turned_away"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class FacePresenceSignal:
    face_detected: bool
    face_count: int
    attention_score: float
    posture_cue: PostureCue


@dataclass(frozen=True)
class VisionAnalysisResult:
    signal: FacePresenceSignal
    frame_retained: bool
    biometric_identity_stored: bool
    backend: str


@dataclass(frozen=True)
class VisionSequenceResult:
    """Aggregate over a short burst of frames; still no identity anywhere."""

    frames_analysed: int
    frames_with_face: int
    presence_rate: float
    average_attention: float
    dominant_posture: PostureCue
    frame_retained: bool
    biometric_identity_stored: bool


class LocalVisionAnalyzer:
    """Privacy-preserving cue analyser; never stores an image or an embedding."""

    def __init__(
        self,
        detector_callable: Callable[[bytes], tuple[int, float, PostureCue]] | None = None,
        max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES,
    ) -> None:
        self._detector_callable = detector_callable
        self.max_frame_bytes = max_frame_bytes

    def analyze_frame(
        self,
        frame_bytes: bytes,
        camera_consent: bool = False,
    ) -> VisionAnalysisResult:
        if camera_consent is not True:
            raise CameraConsentError(
                "Explicit camera consent is required before analysing a frame."
            )

        if not frame_bytes:
            raise ValueError("Camera frame payload cannot be empty.")

        if len(frame_bytes) > self.max_frame_bytes:
            raise ValueError(
                f"Camera frame exceeds the {self.max_frame_bytes}-byte limit."
            )

        if self._detector_callable is not None:
            face_count, attention, posture = self._detector_callable(frame_bytes)

            return VisionAnalysisResult(
                signal=FacePresenceSignal(
                    face_detected=face_count > 0,
                    face_count=max(0, int(face_count)),
                    attention_score=round(max(0.0, min(0.98, float(attention))), 4),
                    posture_cue=posture,
                ),
                frame_retained=False,
                biometric_identity_stored=False,
                backend="local_vision_callable",
            )

        try:
            import cv2  # type: ignore
            import numpy as np  # type: ignore
        except ImportError:
            raise VisionRuntimeUnavailableError(
                "No local vision runtime: OpenCV is not installed and no "
                "detector callable was injected."
            ) from None

        image = cv2.imdecode(
            np.frombuffer(frame_bytes, dtype=np.uint8), cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            raise ValueError("Invalid image frame bytes.")

        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        faces = cascade.detectMultiScale(image, scaleFactor=1.1, minNeighbors=4)
        count = len(faces)

        # Haar cascade only detects face presence. It does not measure gaze,
        # head pose, or engagement. Reporting a high attention score or
        # "attentive_forward" from presence alone would be dishonest.
        return VisionAnalysisResult(
            signal=FacePresenceSignal(
                face_detected=count > 0,
                face_count=count,
                attention_score=0.0,
                posture_cue=PostureCue.UNKNOWN,
            ),
            frame_retained=False,
            biometric_identity_stored=False,
            backend="opencv_local",
        )

    def analyze_sequence(
        self,
        frames: Sequence[bytes],
        camera_consent: bool = False,
    ) -> VisionSequenceResult:
        """Analyse a short burst and summarise it.

        A single frame says very little about attention; a few consecutive ones
        say enough to tell "present and looking" from "turned away".
        """
        if camera_consent is not True:
            raise CameraConsentError(
                "Explicit camera consent is required before analysing frames."
            )

        if not frames:
            raise ValueError("At least one frame is required.")

        results = [self.analyze_frame(frame, camera_consent=True) for frame in frames]

        with_face = [r for r in results if r.signal.face_detected]
        attentions = [r.signal.attention_score for r in results]

        posture_counts: dict[PostureCue, int] = {}
        for result in results:
            cue = result.signal.posture_cue
            posture_counts[cue] = posture_counts.get(cue, 0) + 1

        dominant = max(posture_counts, key=posture_counts.get)

        return VisionSequenceResult(
            frames_analysed=len(results),
            frames_with_face=len(with_face),
            presence_rate=round(len(with_face) / len(results), 4),
            average_attention=round(sum(attentions) / len(attentions), 4),
            dominant_posture=dominant,
            frame_retained=False,
            biometric_identity_stored=False,
        )
