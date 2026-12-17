/**
 * Tazvera AI Companion — Functional 2D Avatar Renderer v1
 * Pure vanilla JS (zero CDN, zero remote scripts, zero frameworks).
 *
 * Security & Privacy guarantees:
 * - Never activates camera automatically. Requires explicit Start Camera click + user consent.
 * - Keeps optional CLIENT_API_KEY strictly in closure memory (never persisted to browser storage or logs).
 * - Processes small downscaled frames locally at a controlled rate with overlap protection.
 * - Never saves camera frames, biometric identity, or facial embeddings.
 * - Stop Camera immediately stops every MediaStream track.
 */
(function (root) {
  "use strict";

  const PERSONA_PALETTES = {
    alpha: { label: "Bhau", skin: "#D99B72", skinShadow: "#B67850", hair: "#1A1D1B", accent: "#4CF27E" },
    beta:  { label: "Tai",  skin: "#E0A57E", skinShadow: "#BA805B", hair: "#231F20", accent: "#4CF27E" },
    gamma: { label: "Guru", skin: "#C98D67", skinShadow: "#9E6A49", hair: "#9CA3AF", accent: "#4CF27E" },
    delta: { label: "Mitra",skin: "#D4956A", skinShadow: "#AB714B", hair: "#111827", accent: "#4CF27E" }
  };

  function clamp(v, min, max) {
    const n = Number(v);
    if (!Number.isFinite(n)) return 0;
    return Math.max(min, Math.min(max, n));
  }

  function createDefaultState() {
    return {
      persona: "alpha",
      eye_gaze_x: 0.0,
      eye_gaze_y: 0.0,
      eye_blink: 0.0,
      mouth_open: 0.0,
      brow_raise: 0.0,
      head_yaw: 0.0,
      head_pitch: 0.0,
      local_only: true,
      biometric_stored: false,
      personality_inferred: false
    };
  }

  class AvatarRenderer {
    constructor(canvas, options = {}) {
      this.canvas = canvas;
      this.ctx = canvas && canvas.getContext ? canvas.getContext("2d") : null;
      this.state = createDefaultState();
      this.targetState = createDefaultState();
      this.onStatus = typeof options.onStatus === "function" ? options.onStatus : function () {};

      // Strictly in-memory only; never written to browser storage or logs
      this._clientApiKey = "";
      this._cameraStream = null;
      this._videoEl = options.videoEl || null;
      this._captureCanvas = options.captureCanvas || null;
      this._captureTimer = null;
      this._requestInFlight = false;
      this._frameIntervalMs = Math.max(250, Number(options.frameIntervalMs) || 400);
      this._captureWidth = 160;
      this._captureHeight = 120;
      this._rafId = null;
      this._blinkOverride = 0.0;
      this._running = false;
    }

    setClientApiKey(key) {
      this._clientApiKey = typeof key === "string" ? key.trim() : "";
    }

    clearClientApiKey() {
      this._clientApiKey = "";
    }

    getHeaders() {
      const headers = { "Content-Type": "application/json" };
      if (this._clientApiKey) {
        headers["X-Tazvera-Key"] = this._clientApiKey;
      }
      return headers;
    }

    applyAvatarState(nextState) {
      if (!nextState || typeof nextState !== "object") return;
      const persona = Object.prototype.hasOwnProperty.call(PERSONA_PALETTES, nextState.persona)
        ? nextState.persona
        : "alpha";
      this.targetState = {
        persona: persona,
        eye_gaze_x: clamp(nextState.eye_gaze_x, -1, 1),
        eye_gaze_y: clamp(nextState.eye_gaze_y, -1, 1),
        eye_blink: clamp(nextState.eye_blink, 0, 1),
        mouth_open: clamp(nextState.mouth_open, 0, 1),
        brow_raise: clamp(nextState.brow_raise, -1, 1),
        head_yaw: clamp(nextState.head_yaw, -1, 1),
        head_pitch: clamp(nextState.head_pitch, -1, 1),
        local_only: true,
        biometric_stored: false,
        personality_inferred: false
      };
    }

    setPersona(persona) {
      if (Object.prototype.hasOwnProperty.call(PERSONA_PALETTES, persona)) {
        this.targetState.persona = persona;
        this.state.persona = persona;
        this.renderFrame();
      }
    }

    _lerp(a, b, t) {
      return a + (b - a) * t;
    }

    stepAnimation() {
      const t = 0.25;
      this.state.persona = this.targetState.persona;
      this.state.eye_gaze_x = this._lerp(this.state.eye_gaze_x, this.targetState.eye_gaze_x, t);
      this.state.eye_gaze_y = this._lerp(this.state.eye_gaze_y, this.targetState.eye_gaze_y, t);
      this.state.eye_blink = this._lerp(this.state.eye_blink, Math.max(this.targetState.eye_blink, this._blinkOverride), 0.45);
      this.state.mouth_open = this._lerp(this.state.mouth_open, this.targetState.mouth_open, 0.35);
      this.state.brow_raise = this._lerp(this.state.brow_raise, this.targetState.brow_raise, 0.25);
      this.state.head_yaw = this._lerp(this.state.head_yaw, this.targetState.head_yaw, 0.22);
      this.state.head_pitch = this._lerp(this.state.head_pitch, this.targetState.head_pitch, 0.22);
      this.renderFrame();
    }

    renderFrame() {
      if (!this.ctx || !this.canvas) return;
      const ctx = this.ctx;
      const w = this.canvas.width || 320;
      const h = this.canvas.height || 360;
      const cx = w / 2;
      const cy = h / 2 - 6;
      const pal = PERSONA_PALETTES[this.state.persona] || PERSONA_PALETTES.alpha;

      ctx.clearRect(0, 0, w, h);

      // Background subtle dark radial glow matching Tazvera theme (#050806 / #016B57)
      const bg = ctx.createRadialGradient(cx, cy - 20, 12, cx, cy, Math.max(w, h) * 0.65);
      bg.addColorStop(0, "#102119");
      bg.addColorStop(1, "#050806");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      // Head translation & rotation from head_yaw / head_pitch
      const headOffsetX = this.state.head_yaw * 16;
      const headOffsetY = this.state.head_pitch * 12;
      const headTilt = this.state.head_yaw * 0.08;

      ctx.save();
      ctx.translate(cx + headOffsetX, cy + headOffsetY);
      ctx.rotate(headTilt);

      // Neck
      ctx.fillStyle = pal.skinShadow;
      ctx.fillRect(-26, 62, 52, 68);

      // Face oval
      ctx.beginPath();
      ctx.ellipse(0, 0, 68, 86, 0, 0, Math.PI * 2);
      ctx.fillStyle = pal.skin;
      ctx.fill();
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = "rgba(76, 242, 126, 0.45)";
      ctx.stroke();

      // Hair crown
      ctx.beginPath();
      ctx.ellipse(0, -56, 66, 36, 0, Math.PI, Math.PI * 2);
      ctx.fillStyle = pal.hair;
      ctx.fill();

      // Eyebrows (vertical lift / furrow from brow_raise)
      const browShiftY = -this.state.brow_raise * 9;
      const browFurrow = Math.max(0, -this.state.brow_raise) * 4;
      ctx.strokeStyle = pal.hair;
      ctx.lineWidth = 4.5;
      ctx.lineCap = "round";

      ctx.beginPath();
      ctx.moveTo(-42, -24 + browShiftY);
      ctx.quadraticCurveTo(-26, -30 + browShiftY - browFurrow, -12, -24 + browShiftY + browFurrow);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(12, -24 + browShiftY + browFurrow);
      ctx.quadraticCurveTo(26, -30 + browShiftY - browFurrow, 42, -24 + browShiftY);
      ctx.stroke();

      // Eyes (blink squashes vertical aperture)
      const eyeOpenFactor = Math.max(0.08, 1.0 - this.state.eye_blink);
      const eyeRy = 9 * eyeOpenFactor;
      const gazeX = this.state.eye_gaze_x * 6;
      const gazeY = this.state.eye_gaze_y * 3.5;

      [-26, 26].forEach((ex) => {
        ctx.beginPath();
        ctx.ellipse(ex, -6, 14, eyeRy, 0, 0, Math.PI * 2);
        ctx.fillStyle = "#FFFFFF";
        ctx.fill();

        if (eyeOpenFactor > 0.25) {
          ctx.beginPath();
          ctx.arc(ex + gazeX, -6 + gazeY, Math.min(5.5, eyeRy * 0.72), 0, Math.PI * 2);
          ctx.fillStyle = "#1F2937";
          ctx.fill();

          ctx.beginPath();
          ctx.arc(ex + gazeX, -6 + gazeY, Math.min(2.6, eyeRy * 0.35), 0, Math.PI * 2);
          ctx.fillStyle = "#050806";
          ctx.fill();
        } else {
          ctx.beginPath();
          ctx.moveTo(ex - 13, -6);
          ctx.lineTo(ex + 13, -6);
          ctx.strokeStyle = pal.skinShadow;
          ctx.lineWidth = 2.5;
          ctx.stroke();
        }
      });

      // Nose
      ctx.beginPath();
      ctx.moveTo(0, -4);
      ctx.lineTo(-5, 22);
      ctx.lineTo(5, 22);
      ctx.strokeStyle = pal.skinShadow;
      ctx.lineWidth = 2.2;
      ctx.stroke();

      // Mouth / Lip-Sync
      const mouthRy = 2.2 + this.state.mouth_open * 13;
      ctx.beginPath();
      ctx.ellipse(0, 44, 18, mouthRy, 0, 0, Math.PI * 2);
      ctx.fillStyle = this.state.mouth_open > 0.12 ? "#5C1D24" : pal.skinShadow;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#8C3B3B";
      ctx.stroke();

      ctx.restore();
    }

    startAnimationLoop() {
      if (this._running) return;
      this._running = true;
      const tick = () => {
        if (!this._running) return;
        this.stepAnimation();
        if (typeof root.requestAnimationFrame === "function") {
          this._rafId = root.requestAnimationFrame(tick);
        }
      };
      tick();
    }

    stopAnimationLoop() {
      this._running = false;
      if (this._rafId !== null && typeof root.cancelAnimationFrame === "function") {
        root.cancelAnimationFrame(this._rafId);
        this._rafId = null;
      }
    }

    triggerBlink() {
      this._blinkOverride = 1.0;
      setTimeout(() => {
        this._blinkOverride = 0.0;
      }, 160);
    }

    async startCamera(hasExplicitConsent) {
      if (hasExplicitConsent !== true) {
        this.onStatus("Camera consent is required before starting the camera.", "warning");
        return false;
      }
      if (!root.navigator || !root.navigator.mediaDevices || typeof root.navigator.mediaDevices.getUserMedia !== "function") {
        this.onStatus("Camera API is unavailable in this browser or device.", "error");
        return false;
      }
      try {
        const stream = await root.navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 320 }, height: { ideal: 240 }, facingMode: "user" },
          audio: false
        });
        this._cameraStream = stream;
        if (this._videoEl) {
          this._videoEl.srcObject = stream;
          if (typeof this._videoEl.play === "function") {
            await this._videoEl.play();
          }
        }
        this.onStatus("Camera active (local downscaled frames only, nothing saved).", "active");
        this._captureTimer = setInterval(() => {
          this._captureAndSync();
        }, this._frameIntervalMs);
        return true;
      } catch (err) {
        const name = err && err.name ? err.name : "";
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          this.onStatus("Camera permission denied. Avatar remains in safe manual mode.", "error");
        } else {
          this.onStatus("Unable to access camera hardware.", "error");
        }
        return false;
      }
    }

    stopCamera() {
      if (this._captureTimer !== null) {
        clearInterval(this._captureTimer);
        this._captureTimer = null;
      }
      if (this._cameraStream && typeof this._cameraStream.getTracks === "function") {
        const tracks = this._cameraStream.getTracks();
        for (let i = 0; i < tracks.length; i += 1) {
          if (tracks[i] && typeof tracks[i].stop === "function") {
            tracks[i].stop();
          }
        }
      }
      this._cameraStream = null;
      if (this._videoEl) {
        this._videoEl.srcObject = null;
      }
      this._requestInFlight = false;
      this.onStatus("Camera stopped. All media tracks released.", "idle");
    }

    async _captureAndSync() {
      // Prevent overlapping requests
      if (this._requestInFlight || !this._cameraStream || !this._videoEl || !this._captureCanvas) {
        return;
      }
      const cctx = this._captureCanvas.getContext("2d");
      if (!cctx) return;

      this._captureCanvas.width = this._captureWidth;
      this._captureCanvas.height = this._captureHeight;
      cctx.drawImage(this._videoEl, 0, 0, this._captureWidth, this._captureHeight);

      const dataUrl = this._captureCanvas.toDataURL("image/jpeg", 0.65);
      const b64 = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;
      await this.syncFromFrameBase64(b64, true);
    }

    async syncFromFrameBase64(frameBase64, cameraConsent) {
      if (this._requestInFlight) return false;
      this._requestInFlight = true;
      try {
        const moveResp = await root.fetch("/vision/movement", {
          method: "POST",
          headers: this.getHeaders(),
          body: JSON.stringify({
            frame_base64: frameBase64,
            camera_consent: Boolean(cameraConsent)
          })
        });

        if (moveResp.status === 503) {
          this.onStatus("Vision is disabled or unavailable on the server (503).", "warning");
          return false;
        }
        if (moveResp.status === 401) {
          this.onStatus("Authentication required: enter a valid CLIENT_API_KEY.", "error");
          return false;
        }
        if (moveResp.status === 403) {
          this.onStatus("Camera consent was not accepted by the server (403).", "error");
          return false;
        }
        if (moveResp.status === 429) {
          this.onStatus("Rate limit reached (429). Slowing down local updates.", "warning");
          return false;
        }
        if (!moveResp.ok) {
          this.onStatus("Vision request failed (" + moveResp.status + ").", "error");
          return false;
        }

        const movement = await moveResp.json();
        return await this.syncAvatarState(movement, this.targetState.persona);
      } catch (_err) {
        this.onStatus("Network error while contacting local server.", "error");
        return false;
      } finally {
        this._requestInFlight = false;
      }
    }

    async syncAvatarState(movementPayload, persona) {
      try {
        const resp = await root.fetch("/avatar/state", {
          method: "POST",
          headers: this.getHeaders(),
          body: JSON.stringify({
            persona: persona || this.targetState.persona,
            movement: movementPayload
          })
        });
        if (resp.status === 401) {
          this.onStatus("Authentication required for /avatar/state (401).", "error");
          return false;
        }
        if (resp.status === 422) {
          this.onStatus("Invalid movement parameters rejected by /avatar/state (422).", "warning");
          return false;
        }
        if (resp.status === 429) {
          this.onStatus("Avatar rate limit reached (429).", "warning");
          return false;
        }
        if (!resp.ok) {
          this.onStatus("Avatar state error (" + resp.status + ").", "error");
          return false;
        }
        const avatarState = await resp.json();
        this.applyAvatarState(avatarState);
        return true;
      } catch (_err) {
        this.onStatus("Unable to reach local /avatar/state endpoint.", "error");
        return false;
      }
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { AvatarRenderer, PERSONA_PALETTES, createDefaultState };
  }
  if (root) {
    root.TazveraAvatar = { AvatarRenderer, PERSONA_PALETTES, createDefaultState };
  }
})(typeof window !== "undefined" ? window : globalThis);
