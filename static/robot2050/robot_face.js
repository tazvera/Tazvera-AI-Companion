/**
 * Tazvera Visor — procedural companion face.
 * Driven only by AvatarRenderState numbers. No human mesh, no biometrics.
 */
(function (global) {
  "use strict";

  const DEFAULT_STATE = {
    eye_gaze_x: 0,
    eye_gaze_y: 0,
    eye_blink: 0,
    mouth_open: 0,
    brow_raise: 0,
    head_yaw: 0,
    head_pitch: 0,
    persona: "alpha",
    visual_style: "robot_2050",
  };

  function clamp(v, a, b) {
    return Math.max(a, Math.min(b, v));
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  class Robot2050Face {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.state = { ...DEFAULT_STATE };
      this._display = { ...DEFAULT_STATE };
      this._t0 = performance.now();
      this._raf = 0;
      this.resize();
      this.start();
    }

    resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const cssW = this.canvas.clientWidth || 340;
      const cssH = cssW;
      this.canvas.width = Math.round(cssW * dpr);
      this.canvas.height = Math.round(cssH * dpr);
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      this.cssW = cssW;
      this.cssH = cssH;
    }

    setState(partial) {
      if (!partial || typeof partial !== "object") return;
      this.state = { ...this.state, ...partial };
    }

    start() {
      const loop = (now) => {
        this._raf = requestAnimationFrame(loop);
        this._tick(now);
        this._draw(now);
      };
      this._raf = requestAnimationFrame(loop);
      window.addEventListener("resize", () => this.resize());
    }

    stop() {
      cancelAnimationFrame(this._raf);
    }

    _tick(now) {
      // Smooth toward target state so motion feels alive, not stepped.
      const d = this._display;
      const s = this.state;
      const k = 0.18;
      d.eye_gaze_x = lerp(d.eye_gaze_x, s.eye_gaze_x, k);
      d.eye_gaze_y = lerp(d.eye_gaze_y, s.eye_gaze_y, k);
      d.eye_blink = lerp(d.eye_blink, s.eye_blink, 0.35);
      d.mouth_open = lerp(d.mouth_open, s.mouth_open, k);
      d.brow_raise = lerp(d.brow_raise, s.brow_raise, k);
      d.head_yaw = lerp(d.head_yaw, s.head_yaw, k);
      d.head_pitch = lerp(d.head_pitch, s.head_pitch, k);
    }

    _draw(now) {
      const ctx = this.ctx;
      const w = this.cssW;
      const h = this.cssH;
      const t = (now - this._t0) / 1000;
      const d = this._display;

      ctx.clearRect(0, 0, w, h);

      // Deep void background
      const bg = ctx.createRadialGradient(w * 0.5, h * 0.42, 10, w * 0.5, h * 0.5, w * 0.55);
      bg.addColorStop(0, "#0c1518");
      bg.addColorStop(0.55, "#070b0e");
      bg.addColorStop(1, "#030506");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      // A slow halo behind the head, so the face sits in light instead of a void.
      const halo = ctx.createRadialGradient(w * 0.5, h * 0.44, 4, w * 0.5, h * 0.44, w * 0.34);
      halo.addColorStop(0, "rgba(76, 242, 126, 0.16)");
      halo.addColorStop(0.55, "rgba(76, 242, 126, 0.05)");
      halo.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = halo;
      ctx.fillRect(0, 0, w, h);

      // A horizon line and a slow sweep, so the background is not dead flat.
      ctx.strokeStyle = "rgba(76, 242, 126, 0.10)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, h * 0.72);
      ctx.lineTo(w, h * 0.72);
      ctx.stroke();

      const sweep = (t * 0.35) % (Math.PI * 2);
      ctx.save();
      ctx.translate(w * 0.5, h * 0.48);
      ctx.rotate(sweep);
      ctx.strokeStyle = "rgba(76, 242, 126, 0.14)";
      ctx.beginPath();
      ctx.arc(0, 0, w * 0.30, 0, Math.PI * 0.35);
      ctx.stroke();
      ctx.restore();

      // Faint orbit rings
      ctx.save();
      ctx.translate(w * 0.5, h * 0.48);
      ctx.strokeStyle = "rgba(76, 242, 126, 0.06)";
      ctx.lineWidth = 1;
      for (let i = 0; i < 3; i++) {
        ctx.beginPath();
        ctx.ellipse(0, 0, 110 + i * 28, 70 + i * 18, 0.2 + i * 0.15, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();

      // Head chassis transform
      const yaw = d.head_yaw * 18;
      const pitch = d.head_pitch * 14;
      ctx.save();
      ctx.translate(w * 0.5 + yaw * 0.8, h * 0.48 + pitch * 0.6);
      ctx.rotate((yaw * Math.PI) / 420);

      this._drawChassis(ctx, t);
      this._drawVisorEyes(ctx, d, t);
      this._drawBrows(ctx, d);
      this._drawMouth(ctx, d, t);
      this._drawCheekVents(ctx, t);

      ctx.restore();

      // Reflection across the face plate: a soft diagonal sheen
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const sheen = ctx.createLinearGradient(-70, -90, 40, 60);
      sheen.addColorStop(0, "rgba(120, 220, 255, 0.06)");
      sheen.addColorStop(0.5, "rgba(120, 220, 255, 0.00)");
      sheen.addColorStop(1, "rgba(61, 255, 240, 0.05)");
      ctx.fillStyle = sheen;
      ctx.fillRect(-110, -130, 220, 260);
      ctx.restore();

      // Soft scanline overlay
      ctx.fillStyle = "rgba(0,0,0,0.08)";
      for (let y = 0; y < h; y += 3) {
        ctx.fillRect(0, y, w, 1);
      }

      // No text drawn on the face: the heading above already says the name, and
      // a label that repeats it is decoration.
    }

    _drawChassis(ctx, t) {
      // Outer shield
      ctx.beginPath();
      ctx.moveTo(-78, -20);
      ctx.bezierCurveTo(-90, -70, -50, -108, 0, -112);
      ctx.bezierCurveTo(50, -108, 90, -70, 78, -20);
      ctx.bezierCurveTo(92, 30, 70, 95, 0, 108);
      ctx.bezierCurveTo(-70, 95, -92, 30, -78, -20);
      ctx.closePath();

      const metal = ctx.createLinearGradient(-90, -110, 90, 110);
      metal.addColorStop(0, "#141a22");
      metal.addColorStop(0.45, "#0b1016");
      metal.addColorStop(1, "#151c26");
      ctx.fillStyle = metal;
      ctx.fill();

      ctx.strokeStyle = "rgba(61, 255, 240, 0.35)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Inner face plate
      ctx.beginPath();
      ctx.moveTo(-58, -8);
      ctx.bezierCurveTo(-66, -48, -36, -78, 0, -82);
      ctx.bezierCurveTo(36, -78, 66, -48, 58, -8);
      ctx.bezierCurveTo(64, 28, 48, 70, 0, 78);
      ctx.bezierCurveTo(-48, 70, -64, 28, -58, -8);
      ctx.closePath();
      const plate = ctx.createRadialGradient(0, 0, 10, 0, 10, 90);
      plate.addColorStop(0, "#121820");
      plate.addColorStop(1, "#080c11");
      ctx.fillStyle = plate;
      ctx.fill();
      ctx.strokeStyle = "rgba(76, 242, 126, 0.12)";
      ctx.stroke();

      // Bevel: a light edge top-left, a dark edge bottom-right, so the
      // shell reads as a solid rather than a flat cut-out.
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(-78, -20);
      ctx.bezierCurveTo(-90, -70, -50, -108, 0, -112);
      ctx.bezierCurveTo(50, -108, 90, -70, 78, -20);
      ctx.bezierCurveTo(92, 30, 70, 95, 0, 108);
      ctx.bezierCurveTo(-70, 95, -92, 30, -78, -20);
      ctx.closePath();
      ctx.clip();

      const rim = ctx.createLinearGradient(-80, -100, 60, 90);
      rim.addColorStop(0, "rgba(190, 255, 250, 0.30)");
      rim.addColorStop(0.45, "rgba(61, 255, 240, 0.05)");
      rim.addColorStop(1, "rgba(0, 0, 0, 0.45)");
      ctx.strokeStyle = rim;
      ctx.lineWidth = 6;
      ctx.stroke();
      ctx.restore();

      // Brow ridge plate, sitting proud of the face plate
      ctx.beginPath();
      ctx.moveTo(-56, -44);
      ctx.quadraticCurveTo(0, -70, 56, -44);
      ctx.quadraticCurveTo(0, -58, -56, -44);
      ctx.closePath();
      const ridge = ctx.createLinearGradient(0, -66, 0, -44);
      ridge.addColorStop(0, "#1b2430");
      ridge.addColorStop(1, "#0a0f15");
      ctx.fillStyle = ridge;
      ctx.fill();
      ctx.strokeStyle = "rgba(61, 255, 240, 0.18)";
      ctx.lineWidth = 1;
      ctx.stroke();

      // Jaw plate with its own light seam
      ctx.beginPath();
      ctx.moveTo(-34, 46);
      ctx.quadraticCurveTo(0, 62, 34, 46);
      ctx.quadraticCurveTo(0, 56, -34, 46);
      ctx.closePath();
      ctx.fillStyle = "#0a0f15";
      ctx.fill();
      ctx.strokeStyle = "rgba(61, 255, 240, 0.14)";
      ctx.stroke();

      // Energy crown line
      const pulse = 0.5 + 0.5 * Math.sin(t * 2.2);
      ctx.strokeStyle = `rgba(61, 255, 240, ${0.25 + pulse * 0.35})`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-40, -88);
      ctx.quadraticCurveTo(0, -100 - pulse * 4, 40, -88);
      ctx.stroke();
    }

    _drawVisorEyes(ctx, d, t) {
      const blink = clamp(d.eye_blink, 0, 1);
      const gx = clamp(d.eye_gaze_x, -1, 1) * 7;
      const gy = clamp(d.eye_gaze_y, -1, 1) * 5;
      const eyeY = -18 + gy * 0.3;
      const open = lerp(11, 1.2, blink);

      const drawEye = (cx) => {
        // Socket
        ctx.beginPath();
        ctx.ellipse(cx, eyeY, 22, 14, 0, 0, Math.PI * 2);
        ctx.fillStyle = "#05080c";
        ctx.fill();
        ctx.strokeStyle = "rgba(61, 255, 240, 0.25)";
        ctx.stroke();

        // Lid clip via scale-like height
        ctx.save();
        ctx.beginPath();
        ctx.ellipse(cx, eyeY, 20, open, 0, 0, Math.PI * 2);
        ctx.clip();

        // Glow core
        const glow = ctx.createRadialGradient(cx + gx, eyeY + gy, 1, cx, eyeY, 18);
        glow.addColorStop(0, "rgba(220, 255, 250, 0.95)");
        glow.addColorStop(0.35, "rgba(61, 255, 240, 0.85)");
        glow.addColorStop(0.75, "rgba(76, 242, 126, 0.35)");
        glow.addColorStop(1, "rgba(76, 242, 126, 0)");
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.ellipse(cx + gx, eyeY + gy, 10, Math.max(open * 0.7, 1), 0, 0, Math.PI * 2);
        ctx.fill();

        // Aperture ring that follows the gaze, like a lens iris
        ctx.strokeStyle = "rgba(61, 255, 240, 0.55)";
        ctx.lineWidth = 1.2;
        for (let ring = 1; ring <= 2; ring++) {
          ctx.beginPath();
          ctx.ellipse(cx + gx * 0.6, eyeY + gy * 0.6, 4 + ring * 3, 3 + ring * 2, 0, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Specular dot: a light source in the room, not in the face
        ctx.fillStyle = "rgba(235, 255, 252, 0.85)";
        ctx.beginPath();
        ctx.ellipse(cx - 4, eyeY - 4, 2.4, 1.8, -0.5, 0, Math.PI * 2);
        ctx.fill();

        // Horizontal visor bars
        ctx.strokeStyle = "rgba(3, 8, 10, 0.55)";
        ctx.lineWidth = 1;
        for (let i = -2; i <= 2; i++) {
          ctx.beginPath();
          ctx.moveTo(cx - 16, eyeY + i * 3.2);
          ctx.lineTo(cx + 16, eyeY + i * 3.2);
          ctx.stroke();
        }
        ctx.restore();
      };

      drawEye(-28 + gx * 0.15);
      drawEye(28 + gx * 0.15);

      // Idle micro flicker
      if (blink < 0.15 && Math.sin(t * 9) > 0.992) {
        ctx.fillStyle = "rgba(255,255,255,0.08)";
        ctx.fillRect(-55, eyeY - 12, 110, 24);
      }
    }

    _drawBrows(ctx, d) {
      const raise = clamp(d.brow_raise, -1, 1);
      const y = -40 - raise * 8;
      const curve = raise >= 0 ? -6 - raise * 4 : 2 - raise * 3;
      ctx.strokeStyle = raise < 0 ? "rgba(255, 120, 100, 0.55)" : "rgba(61, 255, 240, 0.55)";
      ctx.lineWidth = 2.2;
      ctx.lineCap = "round";
      // left
      ctx.beginPath();
      ctx.moveTo(-46, y + 2);
      ctx.quadraticCurveTo(-28, y + curve, -12, y + 1);
      ctx.stroke();
      // right
      ctx.beginPath();
      ctx.moveTo(12, y + 1);
      ctx.quadraticCurveTo(28, y + curve, 46, y + 2);
      ctx.stroke();
    }

    _drawMouth(ctx, d, t) {
      const open = clamp(d.mouth_open, 0, 1);
      const w = lerp(18, 34, open);
      const h = lerp(1.5, 10, open);
      const y = 38;
      const pulse = 0.7 + 0.3 * Math.sin(t * (3 + open * 8));

      ctx.beginPath();
      ctx.roundRect(-w, y - h / 2, w * 2, h, h);
      const g = ctx.createLinearGradient(-w, y, w, y);
      g.addColorStop(0, "rgba(61, 255, 240, 0.15)");
      g.addColorStop(0.5, `rgba(180, 255, 240, ${0.35 + open * 0.45 * pulse})`);
      g.addColorStop(1, "rgba(61, 255, 240, 0.15)");
      ctx.fillStyle = g;
      ctx.fill();
      ctx.strokeStyle = "rgba(76, 242, 126, 0.35)";
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    _drawCheekVents(ctx, t) {
      ctx.strokeStyle = "rgba(76, 242, 126, 0.18)";
      ctx.lineWidth = 1;
      for (const side of [-1, 1]) {
        for (let i = 0; i < 3; i++) {
          const y = 8 + i * 8;
          ctx.beginPath();
          ctx.moveTo(side * 52, y);
          ctx.lineTo(side * (62 + Math.sin(t * 2 + i) * 1.5), y + 3);
          ctx.stroke();
        }
      }
    }
  }

  global.Robot2050Face = Robot2050Face;
})(typeof window !== "undefined" ? window : globalThis);
