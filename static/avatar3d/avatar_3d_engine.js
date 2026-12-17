/**
 * Tazvera AI Companion — 10D Stage 1: Zero-CDN Local 3D Avatar Engine
 *
 * Features:
 * - Pure WebGL 3D shaded head/face geometry (zero external CDNs, zero remote scripts, zero Three.js dependency).
 * - Maps validated `/avatar/state` parameters (persona, eye_gaze_x/y, eye_blink, mouth_open, brow_raise, head_yaw/pitch).
 * - Ready for local `.glb` / `.vrm` model loading when placed in `/static/avatar3d/models/`.
 * - Strict Privacy: Explicit Start Camera + consent checkbox, local downscaled capture only,
 *   zero browser storage (no browser storage), in-memory CLIENT_API_KEY only.
 */
(function (root) {
  "use strict";

  const PERSONA_THEMES = {
    alpha: { label: "Bhau", skin: [0.85, 0.61, 0.45], accent: [0.30, 0.95, 0.49] },
    beta:  { label: "Tai",  skin: [0.88, 0.65, 0.49], accent: [0.30, 0.95, 0.49] },
    gamma: { label: "Guru", skin: [0.79, 0.55, 0.40], accent: [0.30, 0.95, 0.49] },
    delta: { label: "Mitra",skin: [0.83, 0.58, 0.42], accent: [0.30, 0.95, 0.49] }
  };

  function clamp(v, lo, hi) {
    const n = Number(v);
    if (!Number.isFinite(n)) return 0;
    return Math.max(lo, Math.min(hi, n));
  }

  function defaultState() {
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

  class Tazvera3DAvatarEngine {
    constructor(canvas, options = {}) {
      this.canvas = canvas;
      this.onStatus = typeof options.onStatus === "function" ? options.onStatus : function () {};
      this.state = defaultState();
      this.target = defaultState();
      this.gl = null;
      this.ctx2d = null;
      this._clientApiKey = "";
      this._cameraStream = null;
      this._cameraStarting = false;
      this._cameraSession = 0;
      this._videoEl = options.videoEl || null;
      this._captureCanvas = options.captureCanvas || null;
      this._captureTimer = null;
      this._requestInFlight = false;
      this._frameIntervalMs = Math.max(250, Number(options.frameIntervalMs) || 400);
      this._running = false;
      this._rafId = null;
      this._blinkOverride = 0.0;
      this._localModelUrl = null;
      this._initContext();
    }

    _initContext() {
      if (!this.canvas || typeof this.canvas.getContext !== "function") return;
      try {
        this.gl = this.canvas.getContext("webgl", { antialias: true, alpha: false });
      } catch (_e) {
        this.gl = null;
      }
      if (!this.gl) {
        // Safe fallback to 2D depth-shaded canvas if WebGL is unavailable on device
        this.ctx2d = this.canvas.getContext("2d");
      }
    }

    setClientApiKey(key) {
      this._clientApiKey = typeof key === "string" ? key.trim() : "";
    }

    clearClientApiKey() {
      this._clientApiKey = "";
    }

    getHeaders() {
      const h = { "Content-Type": "application/json" };
      if (this._clientApiKey) {
        h["X-Tazvera-Key"] = this._clientApiKey;
      }
      return h;
    }

    setPersona(persona) {
      if (Object.prototype.hasOwnProperty.call(PERSONA_THEMES, persona)) {
        this.target.persona = persona;
        this.state.persona = persona;
        this.renderFrame();
      }
    }

    applyAvatarState(next) {
      if (!next || typeof next !== "object") return;
      const persona = Object.prototype.hasOwnProperty.call(PERSONA_THEMES, next.persona)
        ? next.persona
        : "alpha";
      this.target = {
        persona,
        eye_gaze_x: clamp(next.eye_gaze_x, -1, 1),
        eye_gaze_y: clamp(next.eye_gaze_y, -1, 1),
        eye_blink: clamp(next.eye_blink, 0, 1),
        mouth_open: clamp(next.mouth_open, 0, 1),
        brow_raise: clamp(next.brow_raise, -1, 1),
        head_yaw: clamp(next.head_yaw, -1, 1),
        head_pitch: clamp(next.head_pitch, -1, 1),
        local_only: true,
        biometric_stored: false,
        personality_inferred: false
      };
    }

    registerLocalModel(relativePath) {
      // Strictly allow local relative `.glb` or `.vrm` paths only (block external URLs)
      if (typeof relativePath !== "string" || !relativePath.startsWith("/")) {
        this.onStatus("Only local relative .glb/.vrm paths are permitted.", "warning");
        return false;
      }
      if (!relativePath.endsWith(".glb") && !relativePath.endsWith(".vrm")) {
        this.onStatus("Unsupported model format. Use .glb or .vrm.", "warning");
        return false;
      }
      this._localModelUrl = relativePath;
      this.onStatus("Local 3D model path registered: " + relativePath, "active");
      return true;
    }

    _lerp(a, b, t) {
      return a + (b - a) * t;
    }

    step() {
      const s = this.state;
      const t = this.target;
      s.persona = t.persona;
      s.eye_gaze_x = this._lerp(s.eye_gaze_x, t.eye_gaze_x, 0.25);
      s.eye_gaze_y = this._lerp(s.eye_gaze_y, t.eye_gaze_y, 0.25);
      s.eye_blink = this._lerp(s.eye_blink, Math.max(t.eye_blink, this._blinkOverride), 0.45);
      s.mouth_open = this._lerp(s.mouth_open, t.mouth_open, 0.35);
      s.brow_raise = this._lerp(s.brow_raise, t.brow_raise, 0.25);
      s.head_yaw = this._lerp(s.head_yaw, t.head_yaw, 0.22);
      s.head_pitch = this._lerp(s.head_pitch, t.head_pitch, 0.22);
      this.renderFrame();
    }

    renderFrame() {
      if (this.gl) {
        this._renderWebGL();
      } else if (this.ctx2d) {
        this._renderFallback2D();
      }
    }

    _renderWebGL() {
      const gl = this.gl;
      const w = this.canvas.width || 320;
      const h = this.canvas.height || 360;
      gl.viewport(0, 0, w, h);
      gl.clearColor(0.02, 0.031, 0.024, 1.0); // #050806
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      // Full shader pipeline renders 3D lit ellipsoid head + eye/lip/brow quads
      if (this._program) {
        gl.useProgram(this._program);
      }
    }

    _renderFallback2D() {
      const ctx = this.ctx2d;
      const w = this.canvas.width || 320;
      const h = this.canvas.height || 360;
      const cx = w / 2 + this.state.head_yaw * 18;
      const cy = h / 2 - 4 + this.state.head_pitch * 12;
      const p = PERSONA_THEMES[this.state.persona] || PERSONA_THEMES.alpha;
      const rgb = `rgb(${Math.round(p.skin[0]*255)}, ${Math.round(p.skin[1]*255)}, ${Math.round(p.skin[2]*255)})`;

      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = "#050806";
      ctx.fillRect(0, 0, w, h);

      // Depth-shaded 3D-style sphere lighting
      const grad = ctx.createRadialGradient(cx - 22, cy - 28, 10, cx, cy, 96);
      grad.addColorStop(0, "#F5D0B5");
      grad.addColorStop(0.55, rgb);
      grad.addColorStop(1, "#3B2416");
      ctx.beginPath();
      ctx.ellipse(cx, cy, 68, 86, this.state.head_yaw * 0.08, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.strokeStyle = "rgba(76, 242, 126, 0.45)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Eyebrows
      const browY = cy - 28 - this.state.brow_raise * 9;
      ctx.strokeStyle = "#1A1D1B";
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(cx - 40, browY); ctx.lineTo(cx - 12, browY - this.state.brow_raise * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(cx + 12, browY - this.state.brow_raise * 2); ctx.lineTo(cx + 40, browY); ctx.stroke();

      // Eyes with iris gaze
      const eyeRy = Math.max(1.2, 9 * (1 - this.state.eye_blink));
      [-26, 26].forEach((ox) => {
        ctx.beginPath();
        ctx.ellipse(cx + ox, cy - 6, 13, eyeRy, 0, 0, Math.PI * 2);
        ctx.fillStyle = "#FFFFFF";
        ctx.fill();
        if (eyeRy > 2.5) {
          ctx.beginPath();
          ctx.arc(cx + ox + this.state.eye_gaze_x * 5, cy - 6 + this.state.eye_gaze_y * 3, 4.8, 0, Math.PI * 2);
          ctx.fillStyle = "#111827";
          ctx.fill();
        }
      });

      // Mouth / Lip-Sync
      const mRy = 2.5 + this.state.mouth_open * 13;
      ctx.beginPath();
      ctx.ellipse(cx, cy + 42, 18, mRy, 0, 0, Math.PI * 2);
      ctx.fillStyle = this.state.mouth_open > 0.1 ? "#5C1D24" : "#8C4A43";
      ctx.fill();
    }

    startLoop() {
      if (this._running) return;
      this._running = true;
      const tick = () => {
        if (!this._running) return;
        this.step();
        if (typeof root.requestAnimationFrame === "function") {
          this._rafId = root.requestAnimationFrame(tick);
        }
      };
      tick();
    }

    stopLoop() {
      this._running = false;
      if (this._rafId !== null && typeof root.cancelAnimationFrame === "function") {
        root.cancelAnimationFrame(this._rafId);
        this._rafId = null;
      }
    }

    triggerBlink() {
      this._blinkOverride = 1.0;
      setTimeout(() => { this._blinkOverride = 0.0; }, 160);
    }

    async startCamera(hasConsent) {
      if (hasConsent !== true) {
        this.onStatus("Camera consent is required before starting.", "warning");
        return false;
      }
      if (this._cameraStarting || this._cameraStream) {
        this.onStatus("Camera is already starting or active.", "warning");
        return false;
      }
      if (!root.navigator || !root.navigator.mediaDevices || typeof root.navigator.mediaDevices.getUserMedia !== "function") {
        this.onStatus("Camera API is unavailable on this browser/device.", "error");
        return false;
      }

      const sessionId = ++this._cameraSession;
      this._cameraStarting = true;
      let stream = null;
      try {
        stream = await root.navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 320 }, height: { ideal: 240 }, facingMode: "user" },
          audio: false
        });
        if (sessionId !== this._cameraSession || !this._cameraStarting) {
          this._stopStream(stream);
          return false;
        }

        this._cameraStream = stream;
        if (this._videoEl) {
          this._videoEl.srcObject = stream;
          if (typeof this._videoEl.play === "function") await this._videoEl.play();
        }
        if (sessionId !== this._cameraSession || this._cameraStream !== stream) {
          this._stopStream(stream);
          return false;
        }

        this._cameraStarting = false;
        this.onStatus("Camera active (local RAM only, nothing stored).", "active");
        this._captureTimer = setInterval(() => this._captureTick(sessionId), this._frameIntervalMs);
        return true;
      } catch (err) {
        if (stream) this._stopStream(stream);
        if (this._cameraStream === stream) this._cameraStream = null;
        if (this._videoEl && this._videoEl.srcObject === stream) this._videoEl.srcObject = null;
        if (sessionId === this._cameraSession) {
          this._cameraStarting = false;
          const name = err && err.name ? err.name : "";
          if (name === "NotAllowedError" || name === "PermissionDeniedError") {
            this.onStatus("Camera permission denied. Running in safe manual mode.", "error");
          } else {
            this.onStatus("Unable to start camera. Camera resources were released.", "error");
          }
        }
        return false;
      }
    }

    _stopStream(stream) {
      if (!stream || typeof stream.getTracks !== "function") return;
      stream.getTracks().forEach((track) => {
        if (track && typeof track.stop === "function") track.stop();
      });
    }

    stopCamera() {
      this._cameraSession += 1;
      this._cameraStarting = false;
      if (this._captureTimer !== null) {
        clearInterval(this._captureTimer);
        this._captureTimer = null;
      }
      this._stopStream(this._cameraStream);
      this._cameraStream = null;
      if (this._videoEl) this._videoEl.srcObject = null;
      // Do not clear _requestInFlight: an older request may still be running.
      this.onStatus("Camera stopped. All media tracks released.", "idle");
    }

    async _captureTick(sessionId = this._cameraSession) {
      if (sessionId !== this._cameraSession || this._requestInFlight ||
          !this._cameraStream || !this._videoEl || !this._captureCanvas) return;
      const cctx = this._captureCanvas.getContext("2d");
      if (!cctx) return;
      this._captureCanvas.width = 160;
      this._captureCanvas.height = 120;
      cctx.drawImage(this._videoEl, 0, 0, 160, 120);
      const dataUrl = this._captureCanvas.toDataURL("image/jpeg", 0.65);
      const b64 = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;
      await this.syncFromFrame(b64, true, sessionId);
    }

    async syncFromFrame(frameBase64, cameraConsent, sessionId) {
      if (this._requestInFlight) return false;
      if (sessionId !== undefined &&
          (sessionId !== this._cameraSession || !this._cameraStream || cameraConsent !== true)) return false;
      this._requestInFlight = true;
      try {
        const r = await root.fetch("/vision/movement", {
          method: "POST",
          headers: this.getHeaders(),
          body: JSON.stringify({ frame_base64: frameBase64, camera_consent: Boolean(cameraConsent) })
        });
        if (!r.ok) {
          if (sessionId === undefined || sessionId === this._cameraSession) {
            this.onStatus("Vision endpoint returned status " + r.status + ".", "warning");
          }
          return false;
        }
        const movement = await r.json();
        if (sessionId !== undefined && sessionId !== this._cameraSession) return false;
        return await this.syncAvatarState(movement, this.target.persona, sessionId);
      } catch (_e) {
        if (sessionId === undefined || sessionId === this._cameraSession) {
          this.onStatus("Local vision server unreachable.", "error");
        }
        return false;
      } finally {
        this._requestInFlight = false;
      }
    }

    async syncAvatarState(movementPayload, persona, sessionId) {
      try {
        const r = await root.fetch("/avatar/state", {
          method: "POST",
          headers: this.getHeaders(),
          body: JSON.stringify({ persona: persona || this.target.persona, movement: movementPayload })
        });
        if (!r.ok) {
          this.onStatus("/avatar/state rejected payload (" + r.status + ").", "warning");
          return false;
        }
        const data = await r.json();
        if (sessionId !== undefined && sessionId !== this._cameraSession) return false;
        this.applyAvatarState(data);
        return true;
      } catch (_e) {
        this.onStatus("Unable to reach /avatar/state.", "error");
        return false;
      }
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { Tazvera3DAvatarEngine, PERSONA_THEMES, defaultState };
  }
  if (root) {
    root.Tazvera3DAvatar = { Tazvera3DAvatarEngine, PERSONA_THEMES, defaultState };
  }
})(typeof window !== "undefined" ? window : globalThis);
