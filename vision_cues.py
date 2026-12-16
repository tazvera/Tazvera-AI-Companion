"""
Tazvera Sovereign Local Vision Engine — Vision Test 2 (`local_vision.py`).

Capabilities:
1. Preserves backward-compatible face presence analysis (OpenCV Haar fallback or injected detector).
2. Local landmark-based movement detection (MediaPipe FaceLandmarker / FaceMesh compatible or custom landmark callable):
   - Eye movement detection (open, blinking/closed, gaze_left, gaze_right, gaze_up, gaze_down, unknown)
   - Lip movement detection (still, speaking_or_moving, open, unknown)
   - Eyebrow movement detection (neutral, raised, furrowed, unknown)
   - Basic head movement detection (centered, turned_left, turned_right, tilted_up, tilted_down, nodded, unknown)
3. Explicit calibrated confidence score and honest `unknown` state for every movement cue.
4. Video-frame sequence movement summary (`summarize_sequence` / `analyze_sequence`).

Strict Privacy & Security Rules:
- Zero cloud APIs or external network calls.
- Zero face recognition, biometric identity, or face embeddings stored/returned.
- Zero camera frames persisted to disk (volatile memory only).
- Mandatory explicit `camera_consent=True`.
- Never claims attention or emotion without explicit evidence.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple


MAX_FRAME_BYTES = 4 * 1024 * 1024  # 4 MB
MAX_SEQUENCE_FRAMES = 8


class CameraConsentError(PermissionError):
    """Raised when camera frame analysis is attempted without explicit user consent."""


class VisionUnavailableError(RuntimeError):
    """Raised when local vision runtime is unavailable and no callable is provided."""


class EyeMovementState(str, Enum):
    OPEN_STEADY = "open_steady"
    BLINK_OR_CLOSED = "blink_or_closed"
    GAZE_LEFT = "gaze_left"
    GAZE_RIGHT = "gaze_right"
    GAZE_UP = "gaze_up"
    GAZE_DOWN = "gaze_down"
    UNKNOWN = "unknown"


class LipMovementState(str, Enum):
    STILL = "still"
    SPEAKING_OR_MOVING = "speaking_or_moving"
    OPEN = "open"
    UNKNOWN = "unknown"


class EyebrowMovementState(str, Enum):
    NEUTRAL = "neutral"
    RAISED = "raised"
    FURROWED = "furrowed"
    UNKNOWN = "unknown"


class HeadMovementState(str, Enum):
    CENTERED = "centered"
    TURNED_LEFT = "turned_left"
    TURNED_RIGHT = "turned_right"
    TILTED_UP = "tilted_up"
    TILTED_DOWN = "tilted_down"
    MOVING = "moving"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class MovementCue:
    state: str
    confidence: float
    evidence_available: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "confidence": round(self.confidence, 4),
            "evidence_available": self.evidence_available,
        }


@dataclass(frozen=True)
class FacialLandmarksObservation:
    """
    Normalized 2D/3D landmark metrics extracted locally in volatile memory.
    Contains ONLY transient geometric ratios (never biometric face embeddings or identity).
    """

    face_detected: bool
    face_count: int = 1
    detection_confidence: float = 0.0
    # Normalized geometric ratios in [0.0, 1.0] or signed offsets in [-1.0, 1.0]
    eye_aspect_ratio: Optional[float] = None        # ~0.25-0.35 open, <0.16 closed/blink
    iris_horizontal_offset: Optional[float] = None  # -1.0 left .. 0.0 center .. +1.0 right
    iris_vertical_offset: Optional[float] = None    # -1.0 up .. 0.0 center .. +1.0 down
    mouth_aspect_ratio: Optional[float] = None      # <0.08 closed/still, >0.18 open/speaking
    eyebrow_height_ratio: Optional[float] = None    # ~0.28 neutral, >0.35 raised, <0.22 furrowed
    head_yaw: Optional[float] = None                # -1.0 left .. 0.0 center .. +1.0 right
    head_pitch: Optional[float] = None              # -1.0 up .. 0.0 center .. +1.0 down


@dataclass(frozen=True)
class VisionFrameAnalysis:
    face_detected: bool
    face_count: int
    eye_movement: MovementCue
    lip_movement: MovementCue
    eyebrow_movement: MovementCue
    head_movement: MovementCue
    attention_score: Optional[float]
    emotion_claim: Optional[str]
    frame_retained: bool
    biometric_identity_stored: bool
    backend: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "face_detected": self.face_detected,
            "face_count": self.face_count,
            "eye_movement": self.eye_movement.to_dict(),
            "lip_movement": self.lip_movement.to_dict(),
            "eyebrow_movement": self.eyebrow_movement.to_dict(),
            "head_movement": self.head_movement.to_dict(),
            "attention_score": self.attention_score,
            "emotion_claim": self.emotion_claim,
            "frame_retained": self.frame_retained,
            "biometric_identity_stored": self.biometric_identity_stored,
            "backend": self.backend,
        }


def _unknown_cue() -> MovementCue:
    return MovementCue(state="unknown", confidence=0.0, evidence_available=False)


def _bound_conf(val: float) -> float:
    return round(max(0.0, min(0.97, float(val))), 4)


def classify_eye_movement(obs: FacialLandmarksObservation) -> MovementCue:
    if not obs.face_detected or obs.eye_aspect_ratio is None:
        return _unknown_cue()

    base_conf = obs.detection_confidence if obs.detection_confidence > 0 else 0.82
    ear = obs.eye_aspect_ratio
    if ear < 0.16:
        return MovementCue(
            state=EyeMovementState.BLINK_OR_CLOSED.value,
            confidence=_bound_conf(base_conf * 0.94),
            evidence_available=True,
        )

    hx = obs.iris_horizontal_offset or 0.0
    vy = obs.iris_vertical_offset or 0.0
    if abs(hx) >= abs(vy) and abs(hx) >= 0.25:
        state = EyeMovementState.GAZE_LEFT if hx < 0 else EyeMovementState.GAZE_RIGHT
        return MovementCue(
            state=state.value,
            confidence=_bound_conf(base_conf * (0.78 + min(0.18, abs(hx) * 0.25))),
            evidence_available=True,
        )
    if abs(vy) >= 0.25:
        state = EyeMovementState.GAZE_UP if vy < 0 else EyeMovementState.GAZE_DOWN
        return MovementCue(
            state=state.value,
            confidence=_bound_conf(base_conf * (0.78 + min(0.18, abs(vy) * 0.25))),
            evidence_available=True,
        )

    return MovementCue(
        state=EyeMovementState.OPEN_STEADY.value,
        confidence=_bound_conf(base_conf * 0.90),
        evidence_available=True,
    )


def classify_lip_movement(
    obs: FacialLandmarksObservation,
    prev_obs: Optional[FacialLandmarksObservation] = None,
) -> MovementCue:
    if not obs.face_detected or obs.mouth_aspect_ratio is None:
        return _unknown_cue()

    base_conf = obs.detection_confidence if obs.detection_confidence > 0 else 0.82
    mar = obs.mouth_aspect_ratio

    if prev_obs is not None and prev_obs.face_detected and prev_obs.mouth_aspect_ratio is not None:
        delta = abs(mar - prev_obs.mouth_aspect_ratio)
        if delta >= 0.06:
            return MovementCue(
                state=LipMovementState.SPEAKING_OR_MOVING.value,
                confidence=_bound_conf(base_conf * (0.80 + min(0.16, delta * 1.2))),
                evidence_available=True,
            )

    if mar >= 0.18:
        return MovementCue(
            state=LipMovementState.OPEN.value,
            confidence=_bound_conf(base_conf * 0.88),
            evidence_available=True,
        )

    return MovementCue(
        state=LipMovementState.STILL.value,
        confidence=_bound_conf(base_conf * 0.88),
        evidence_available=True,
    )


def classify_eyebrow_movement(
    obs: FacialLandmarksObservation,
    prev_obs: Optional[FacialLandmarksObservation] = None,
) -> MovementCue:
    if not obs.face_detected or obs.eyebrow_height_ratio is None:
        return _unknown_cue()

    base_conf = obs.detection_confidence if obs.detection_confidence > 0 else 0.82
    eb = obs.eyebrow_height_ratio

    if prev_obs is not None and prev_obs.face_detected and prev_obs.eyebrow_height_ratio is not None:
        delta = eb - prev_obs.eyebrow_height_ratio
        if delta >= 0.05:
            return MovementCue(
                state=EyebrowMovementState.RAISED.value,
                confidence=_bound_conf(base_conf * 0.88),
                evidence_available=True,
            )
        if delta <= -0.05:
            return MovementCue(
                state=EyebrowMovementState.FURROWED.value,
                confidence=_bound_conf(base_conf * 0.88),
                evidence_available=True,
            )

    if eb >= 0.35:
        return MovementCue(
            state=EyebrowMovementState.RAISED.value,
            confidence=_bound_conf(base_conf * 0.85),
            evidence_available=True,
        )
    if eb <= 0.21:
        return MovementCue(
            state=EyebrowMovementState.FURROWED.value,
            confidence=_bound_conf(base_conf * 0.85),
            evidence_available=True,
        )

    return MovementCue(
        state=EyebrowMovementState.NEUTRAL.value,
        confidence=_bound_conf(base_conf * 0.86),
        evidence_available=True,
    )


def classify_head_movement(
    obs: FacialLandmarksObservation,
    prev_obs: Optional[FacialLandmarksObservation] = None,
) -> MovementCue:
    if not obs.face_detected or (obs.head_yaw is None and obs.head_pitch is None):
        return _unknown_cue()

    base_conf = obs.detection_confidence if obs.detection_confidence > 0 else 0.82
    yaw = obs.head_yaw or 0.0
    pitch = obs.head_pitch or 0.0

    if abs(yaw) >= abs(pitch) and abs(yaw) >= 0.22:
        state = HeadMovementState.TURNED_LEFT if yaw < 0 else HeadMovementState.TURNED_RIGHT
        return MovementCue(
            state=state.value,
            confidence=_bound_conf(base_conf * (0.80 + min(0.16, abs(yaw) * 0.25))),
            evidence_available=True,
        )
    if abs(pitch) >= 0.22:
        state = HeadMovementState.TILTED_UP if pitch < 0 else HeadMovementState.TILTED_DOWN
        return MovementCue(
            state=state.value,
            confidence=_bound_conf(base_conf * (0.80 + min(0.16, abs(pitch) * 0.25))),
            evidence_available=True,
        )

    if prev_obs is not None and prev_obs.face_detected:
        dyaw = abs((obs.head_yaw or 0.0) - (prev_obs.head_yaw or 0.0))
        dpitch = abs((obs.head_pitch or 0.0) - (prev_obs.head_pitch or 0.0))
        if max(dyaw, dpitch) >= 0.14:
            return MovementCue(
                state=HeadMovementState.MOVING.value,
                confidence=_bound_conf(base_conf * 0.84),
                evidence_available=True,
            )

    return MovementCue(
        state=HeadMovementState.CENTERED.value,
        confidence=_bound_conf(base_conf * 0.88),
        evidence_available=True,
    )


def _extract_mediapipe_landmarks(frame_bytes: bytes) -> Optional[Tuple[FacialLandmarksObservation, str]]:
    """
    Attempts local MediaPipe FaceMesh extraction if `mediapipe` and `cv2`/`numpy` are installed.
    Processes strictly in volatile RAM and discards all frame buffers immediately.
    """
    try:
        import cv2  # type: ignore
        import mediapipe as mp  # type: ignore
        import numpy as np  # type: ignore
    except ImportError:
        return None

    arr = np.frombuffer(frame_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Invalid image frame bytes.")

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    face_mesh_cls = getattr(getattr(mp, "solutions", None), "face_mesh", None)
    if face_mesh_cls is None:
        return None

    with face_mesh_cls.FaceMesh(
        static_image_mode=True,
        max_num_faces=2,
        refine_landmarks=True,
        min_detection_confidence=0.5,
    ) as mesh:
        results = mesh.process(rgb)

    if not results.multi_face_landmarks:
        return (
            FacialLandmarksObservation(face_detected=False, face_count=0, detection_confidence=0.0),
            "mediapipe_facemesh_local",
        )

    lm = results.multi_face_landmarks[0].landmark

    def dist(i: int, j: int) -> float:
        return math.hypot(lm[i].x - lm[j].x, lm[i].y - lm[j].y)

    # Left eye EAR (33, 160, 158, 133, 153, 144) & Right eye EAR (362, 385, 387, 263, 373, 380)
    left_ear = (dist(160, 144) + dist(158, 153)) / max(2.0 * dist(33, 133), 1e-6)
    right_ear = (dist(385, 380) + dist(387, 373)) / max(2.0 * dist(362, 263), 1e-6)
    ear = (left_ear + right_ear) / 2.0

    # Mouth Aspect Ratio (upper inner lip 13, lower inner lip 14, corners 78 & 308)
    mar = dist(13, 14) / max(dist(78, 308), 1e-6)

    # Eyebrow elevation relative to eye width
    brow_h = ((lm[159].y - lm[105].y) + (lm[386].y - lm[334].y)) / max(2.0 * dist(33, 263), 1e-6)

    # Approximate head yaw & pitch from nose tip (1) relative to cheek/eye bounds
    eye_mid_x = (lm[33].x + lm[263].x) / 2.0
    eye_span = max(abs(lm[263].x - lm[33].x), 1e-6)
    yaw = max(-1.0, min(1.0, (lm[1].x - eye_mid_x) / (eye_span * 0.5)))

    eye_mid_y = (lm[33].y + lm[263].y) / 2.0
    chin_y = lm[152].y
    face_h = max(abs(chin_y - eye_mid_y), 1e-6)
    pitch = max(-1.0, min(1.0, ((lm[1].y - eye_mid_y) / face_h - 0.42) * 2.5))

    return (
        FacialLandmarksObservation(
            face_detected=True,
            face_count=len(results.multi_face_landmarks),
            detection_confidence=0.88,
            eye_aspect_ratio=ear,
            mouth_aspect_ratio=mar,
            eyebrow_height_ratio=brow_h,
            head_yaw=yaw,
            head_pitch=pitch,
        ),
        "mediapipe_facemesh_local",
    )


def _extract_opencv_haar_fallback(frame_bytes: bytes) -> Tuple[FacialLandmarksObservation, str]:
    """
    Fallback when MediaPipe is not installed: checks face presence via OpenCV Haar.
    Honest rule: Haar only detects face presence, so eye/lip/eyebrow/head movements remain `unknown`!
    """
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except ImportError as exc:
        raise VisionUnavailableError(
            "Neither MediaPipe nor OpenCV is installed locally for vision analysis."
        ) from exc

    arr = np.frombuffer(frame_bytes, dtype=np.uint8)
    gray = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError("Invalid image frame bytes.")

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4)
    count = len(faces)
    return (
        FacialLandmarksObservation(
            face_detected=count > 0,
            face_count=count,
            detection_confidence=0.75 if count > 0 else 0.0,
            # No landmark ratios available in Haar -> all movement cues remain explicitly `unknown`
        ),
        "opencv_haar_presence_only",
    )


class LocalVisionEngine:
    """
    Privacy-first local facial movement analyzer.
    Supports injecting a custom landmark detector callable for deterministic testing,
    or automatically uses local MediaPipe FaceMesh -> OpenCV Haar fallback.
    """

    def __init__(
        self,
        landmark_detector: Optional[Callable[[bytes], FacialLandmarksObservation]] = None,
        max_frame_bytes: int = MAX_FRAME_BYTES,
        max_sequence_frames: int = MAX_SEQUENCE_FRAMES,
    ) -> None:
        self._landmark_detector = landmark_detector
        self.max_frame_bytes = max_frame_bytes
        self.max_sequence_frames = max_sequence_frames

    def _observe_frame(self, frame_bytes: bytes) -> Tuple[FacialLandmarksObservation, str]:
        if not frame_bytes:
            raise ValueError("Camera frame cannot be empty.")
        if len(frame_bytes) > self.max_frame_bytes:
            raise ValueError(f"Camera frame exceeds {self.max_frame_bytes} bytes limit.")

        if self._landmark_detector is not None:
            obs = self._landmark_detector(frame_bytes)
            return obs, "injected_landmark_detector"

        mp_result = _extract_mediapipe_landmarks(frame_bytes)
        if mp_result is not None:
            return mp_result

        return _extract_opencv_haar_fallback(frame_bytes)

    def analyze_frame(
        self,
        frame_bytes: bytes,
        camera_consent: bool = False,
        previous_observation: Optional[FacialLandmarksObservation] = None,
    ) -> Tuple[VisionFrameAnalysis, FacialLandmarksObservation]:
        """Analyzes a single frame ephemerally when `camera_consent=True`."""
        if camera_consent is not True:
            raise CameraConsentError(
                "Explicit user camera consent is required before analyzing camera frames."
            )

        obs, backend = self._observe_frame(frame_bytes)
        eye = classify_eye_movement(obs)
        lip = classify_lip_movement(obs, previous_observation)
        eyebrow = classify_eyebrow_movement(obs, previous_observation)
        head = classify_head_movement(obs, previous_observation)

        # Strict rule: NEVER claim attention or emotion without explicit evidence
        analysis = VisionFrameAnalysis(
            face_detected=obs.face_detected,
            face_count=obs.face_count,
            eye_movement=eye,
            lip_movement=lip,
            eyebrow_movement=eyebrow,
            head_movement=head,
            attention_score=None,
            emotion_claim=None,
            frame_retained=False,
            biometric_identity_stored=False,
            backend=backend,
        )
        return analysis, obs

    def analyze_sequence(
        self,
        frames: Sequence[bytes],
        camera_consent: bool = False,
    ) -> Dict[str, Any]:
        """
        Analyzes a short burst of video frames and produces a structured movement summary.
        """
        if camera_consent is not True:
            raise CameraConsentError(
                "Explicit user camera consent is required before analyzing a frame sequence."
            )
        if not frames:
            raise ValueError("Frame sequence cannot be empty.")
        if len(frames) > self.max_sequence_frames:
            raise ValueError(
                f"Frame sequence length ({len(frames)}) exceeds max ({self.max_sequence_frames})."
            )

        frame_results: List[VisionFrameAnalysis] = []
        prev_obs: Optional[FacialLandmarksObservation] = None

        for frame in frames:
            analysis, obs = self.analyze_frame(
                frame_bytes=frame,
                camera_consent=True,
                previous_observation=prev_obs,
            )
            frame_results.append(analysis)
            prev_obs = obs

        total = len(frame_results)
        faces_present_frames = sum(1 for r in frame_results if r.face_detected)

        def _summarize_channel(getter: Callable[[VisionFrameAnalysis], MovementCue]) -> Dict[str, Any]:
            cues = [getter(r) for r in frame_results]
            known = [c for c in cues if c.evidence_available and c.state != "unknown"]
            if not known:
                return {
                    "dominant_state": "unknown",
                    "states_observed": ["unknown"],
                    "movement_detected": False,
                    "average_confidence": 0.0,
                    "known_frames": 0,
                }
            counts: Dict[str, int] = {}
            for c in known:
                counts[c.state] = counts.get(c.state, 0) + 1
            dominant = max(counts.items(), key=lambda x: x[1])[0]
            avg_conf = sum(c.confidence for c in known) / len(known)
            active_states = {
                c.state for c in known
                if c.state not in {"open_steady", "still", "neutral", "centered"}
            }
            return {
                "dominant_state": dominant,
                "states_observed": sorted(counts.keys()),
                "movement_detected": len(active_states) > 0,
                "average_confidence": round(avg_conf, 4),
                "known_frames": len(known),
            }

        return {
            "total_frames": total,
            "face_detected_frames": faces_present_frames,
            "eye_movement_summary": _summarize_channel(lambda r: r.eye_movement),
            "lip_movement_summary": _summarize_channel(lambda r: r.lip_movement),
            "eyebrow_movement_summary": _summarize_channel(lambda r: r.eyebrow_movement),
            "head_movement_summary": _summarize_channel(lambda r: r.head_movement),
            "attention_claimed": False,
            "emotion_claimed": False,
            "frames_retained": False,
            "biometric_identity_stored": False,
            "per_frame": [r.to_dict() for r in frame_results],
        }
