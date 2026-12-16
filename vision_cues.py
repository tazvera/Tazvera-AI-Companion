"""
Tazvera Sovereign Local Vision Engine — Vision Test 2.1 (`local_vision.py`).

Upgrades in Vision Test 2.1:
1. Real MediaPipe FaceMesh (`refine_landmarks=True`) Iris Horizontal & Vertical extraction:
   - Uses left iris landmarks (468..472) within left eye corners (33, 133) and lids (159, 145).
   - Uses right iris landmarks (473..477) within right eye corners (362, 263) and lids (386, 374).
   - Computes calibrated signed `iris_horizontal_offset` (-1.0 left .. +1.0 right) and
     `iris_vertical_offset` (-1.0 up .. +1.0 down) for accurate eye gaze detection.
2. Exposes `extract_iris_offsets_from_landmarks()` so real MediaPipe landmark geometry is
   independently verifiable even on headless CI environments.
3. Preserves Eye, Lip, Eyebrow, and Head movement detection + sequence movement summary.
4. Enforces strict privacy rules: zero cloud APIs, zero face recognition/embeddings,
   zero frame persistence, mandatory explicit `camera_consent=True`, and no unsubstantiated
   attention or emotion claims.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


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
    Transient normalized geometric ratios extracted in volatile RAM.
    Never contains biometric identity vectors or face embeddings.
    """

    face_detected: bool
    face_count: int = 1
    detection_confidence: float = 0.0
    eye_aspect_ratio: Optional[float] = None
    iris_horizontal_offset: Optional[float] = None  # -1.0 left .. 0.0 center .. +1.0 right
    iris_vertical_offset: Optional[float] = None    # -1.0 up .. 0.0 center .. +1.0 down
    mouth_aspect_ratio: Optional[float] = None
    eyebrow_height_ratio: Optional[float] = None
    head_yaw: Optional[float] = None
    head_pitch: Optional[float] = None


@dataclass(frozen=True)
class VisionFrameAnalysis:
    face_detected: bool
    face_count: int
    eye_movement: MovementCue
    lip_movement: MovementCue
    eyebrow_movement: MovementCue
    head_movement: MovementCue
    iris_horizontal_offset: Optional[float]
    iris_vertical_offset: Optional[float]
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
            "iris_horizontal_offset": (
                round(self.iris_horizontal_offset, 4)
                if self.iris_horizontal_offset is not None
                else None
            ),
            "iris_vertical_offset": (
                round(self.iris_vertical_offset, 4)
                if self.iris_vertical_offset is not None
                else None
            ),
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


def _clamp_signed(val: float) -> float:
    return round(max(-1.0, min(1.0, float(val))), 4)


def extract_iris_offsets_from_landmarks(
    landmarks: Sequence[Any],
) -> Tuple[Optional[float], Optional[float]]:
    """
    Computes normalized signed `(iris_horizontal_offset, iris_vertical_offset)` from
    478 MediaPipe FaceMesh (`refine_landmarks=True`) normalized landmark objects (with `.x`, `.y`).

    MediaPipe landmark indices:
    - Left eye: outer corner=33, inner corner=133, upper lid=159, lower lid=145, iris center=468
    - Right eye: inner corner=362, outer corner=263, upper lid=386, lower lid=374, iris center=473
    """
    if len(landmarks) < 478:
        return None, None

    def _eye_offsets(
        left_corner_idx: int,
        right_corner_idx: int,
        top_lid_idx: int,
        bottom_lid_idx: int,
        iris_center_idx: int,
    ) -> Tuple[float, float]:
        lc = landmarks[left_corner_idx]
        rc = landmarks[right_corner_idx]
        tl = landmarks[top_lid_idx]
        bl = landmarks[bottom_lid_idx]
        ic = landmarks[iris_center_idx]

        eye_mid_x = (lc.x + rc.x) / 2.0
        half_width = max(abs(rc.x - lc.x) / 2.0, 1e-6)
        hx = (ic.x - eye_mid_x) / half_width

        eye_mid_y = (tl.y + bl.y) / 2.0
        half_height = max(abs(bl.y - tl.y) / 2.0, 1e-6)
        vy = (ic.y - eye_mid_y) / half_height

        return hx, vy

    # Note: In image coordinates, smaller x is viewer's left (subject's right eye corner 33/362)
    l_hx, l_vy = _eye_offsets(33, 133, 159, 145, 468)
    r_hx, r_vy = _eye_offsets(362, 263, 386, 374, 473)

    avg_hx = _clamp_signed((l_hx + r_hx) / 2.0)
    avg_vy = _clamp_signed((l_vy + r_vy) / 2.0)
    return avg_hx, avg_vy


def build_observation_from_mediapipe_landmarks(
    landmarks: Sequence[Any],
    face_count: int = 1,
    detection_confidence: float = 0.88,
) -> FacialLandmarksObservation:
    """Converts raw MediaPipe FaceMesh landmarks into transient geometric ratios."""
    if not landmarks or len(landmarks) < 468:
        return FacialLandmarksObservation(
            face_detected=False,
            face_count=0,
            detection_confidence=0.0,
        )

    def dist(i: int, j: int) -> float:
        return math.hypot(landmarks[i].x - landmarks[j].x, landmarks[i].y - landmarks[j].y)

    left_ear = (dist(160, 144) + dist(158, 153)) / max(2.0 * dist(33, 133), 1e-6)
    right_ear = (dist(385, 380) + dist(387, 373)) / max(2.0 * dist(362, 263), 1e-6)
    ear = round((left_ear + right_ear) / 2.0, 4)

    iris_hx, iris_vy = extract_iris_offsets_from_landmarks(landmarks)

    mar = round(dist(13, 14) / max(dist(78, 308), 1e-6), 4)
    brow_h = round(
        ((landmarks[159].y - landmarks[105].y) + (landmarks[386].y - landmarks[334].y))
        / max(2.0 * dist(33, 263), 1e-6),
        4,
    )

    eye_mid_x = (landmarks[33].x + landmarks[263].x) / 2.0
    eye_span = max(abs(landmarks[263].x - landmarks[33].x), 1e-6)
    yaw = _clamp_signed((landmarks[1].x - eye_mid_x) / (eye_span * 0.5))

    eye_mid_y = (landmarks[33].y + landmarks[263].y) / 2.0
    chin_y = landmarks[152].y
    face_h = max(abs(chin_y - eye_mid_y), 1e-6)
    pitch = _clamp_signed(((landmarks[1].y - eye_mid_y) / face_h - 0.42) * 2.5)

    return FacialLandmarksObservation(
        face_detected=True,
        face_count=max(1, int(face_count)),
        detection_confidence=detection_confidence,
        eye_aspect_ratio=ear,
        iris_horizontal_offset=iris_hx,
        iris_vertical_offset=iris_vy,
        mouth_aspect_ratio=mar,
        eyebrow_height_ratio=brow_h,
        head_yaw=yaw,
        head_pitch=pitch,
    )


def classify_eye_movement(obs: FacialLandmarksObservation) -> MovementCue:
    """
    Classifies eye state & gaze direction from EAR and Iris horizontal/vertical offsets.
    Returns `unknown` if face is absent or neither EAR nor iris offsets are available.
    """
    if not obs.face_detected:
        return _unknown_cue()

    has_ear = obs.eye_aspect_ratio is not None
    has_iris = (
        obs.iris_horizontal_offset is not None or obs.iris_vertical_offset is not None
    )
    if not has_ear and not has_iris:
        return _unknown_cue()

    base_conf = obs.detection_confidence if obs.detection_confidence > 0 else 0.84

    if has_ear and obs.eye_aspect_ratio < 0.16:
        return MovementCue(
            state=EyeMovementState.BLINK_OR_CLOSED.value,
            confidence=_bound_conf(base_conf * 0.94),
            evidence_available=True,
        )

    if has_iris:
        hx = obs.iris_horizontal_offset or 0.0
        vy = obs.iris_vertical_offset or 0.0
        gaze_threshold = 0.22
        if abs(hx) >= abs(vy) and abs(hx) >= gaze_threshold:
            state = EyeMovementState.GAZE_LEFT if hx < 0 else EyeMovementState.GAZE_RIGHT
            return MovementCue(
                state=state.value,
                confidence=_bound_conf(base_conf * (0.80 + min(0.16, abs(hx) * 0.24))),
                evidence_available=True,
            )
        if abs(vy) >= gaze_threshold:
            state = EyeMovementState.GAZE_UP if vy < 0 else EyeMovementState.GAZE_DOWN
            return MovementCue(
                state=state.value,
                confidence=_bound_conf(base_conf * (0.80 + min(0.16, abs(vy) * 0.24))),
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


def _extract_mediapipe_landmarks(
    frame_bytes: bytes,
) -> Optional[Tuple[FacialLandmarksObservation, str]]:
    """
    Extracts real 478-point MediaPipe FaceMesh landmarks (including Iris landmarks 468 & 473)
    in volatile RAM and immediately releases frame buffers.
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
    obs = build_observation_from_mediapipe_landmarks(
        landmarks=lm,
        face_count=len(results.multi_face_landmarks),
        detection_confidence=0.88,
    )
    return obs, "mediapipe_facemesh_local"


def _extract_opencv_haar_fallback(frame_bytes: bytes) -> Tuple[FacialLandmarksObservation, str]:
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
        ),
        "opencv_haar_presence_only",
    )


class LocalVisionEngine:
    """Privacy-first local facial movement & iris gaze analyzer."""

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
        if camera_consent is not True:
            raise CameraConsentError(
                "Explicit user camera consent is required before analyzing camera frames."
            )

        obs, backend = self._observe_frame(frame_bytes)
        eye = classify_eye_movement(obs)
        lip = classify_lip_movement(obs, previous_observation)
        eyebrow = classify_eyebrow_movement(obs, previous_observation)
        head = classify_head_movement(obs, previous_observation)

        analysis = VisionFrameAnalysis(
            face_detected=obs.face_detected,
            face_count=obs.face_count,
            eye_movement=eye,
            lip_movement=lip,
            eyebrow_movement=eyebrow,
            head_movement=head,
            iris_horizontal_offset=obs.iris_horizontal_offset,
            iris_vertical_offset=obs.iris_vertical_offset,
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
