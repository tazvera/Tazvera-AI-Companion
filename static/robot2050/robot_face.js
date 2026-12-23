/**
 * Tazvera Robot 2050 — visor companion face (v2).
 * Presence-first: no outer frame border, soft shoulders, richer eyes/mouth.
 * Driven by AvatarRenderState. Local only. No human mesh / biometrics.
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
      this.ctx = canvas.getContext("2d");\n      this.embedded = document.body.classList.contains("embedded");
      this.state = { ...DEFAULT_STATE };
      this._display = { ...DEFAULT_STATE };
      this._t0 = performance.now();
      this._raf = 0;
      this._breath = 0;
      this.resize();
      this.start();
    }

    resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const cssW = this.canvas.clientWidth || 360;
      // Slightly taller than wide so shoulders fit without a boxed crop feel.
      const cssH = this.canvas.clientHeight || Math.round(cssW * 1.15);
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
      const d = this._display;
      const s = this.state;
      const k = 0.16;
      d.eye_gaze_x = lerp(d.eye_gaze_x, s.eye_gaze_x, k);
      d.eye_gaze_y = lerp(d.eye_gaze_y, s.eye_gaze_y, k);
      d.eye_blink = lerp(d.eye_blink, s.eye_blink, 0.4);
      d.mouth_open = lerp(d.mouth_open, s.mouth_open, k);
      d.brow_raise = lerp(d.brow_raise, s.brow_raise, k);
      d.head_yaw = lerp(d.head_yaw, s.head_yaw, k);
      d.head_pitch = lerp(d.head_pitch, s.head_pitch, k);
      this._breath = 0.5 + 0.5 * Math.sin((now - this._t0) / 1000 * 1.1);
    }

    _draw(now) {
      const ctx = this.ctx;
      const w = this.cssW;
      const h = this.cssH;
      const t = (now - this._t0) / 1000;
      const d = this._display;

      // Embedded avatar inherits the companion page background.
      if (!this.embedded) {
        const bg = ctx.createRadialGradient(
          w * 0.5, h * 0.38, 8, w * 0.5, h * 0.45, w * 0.72
        );
        bg.addColorStop(0, "#101820");
        bg.addColorStop(0.45, "#070b10");
        bg.addColorStop(1, "#030507");
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, w, h);
      }

      // Soft ambient glow behind the figure (presence, not a border).
      const aura = ctx.createRadialGradient(
        w * 0.5,
        h * 0.42,
        20,
        w * 0.5,
        h * 0.45,
        w * 0.42
      );
      aura.addColorStop(0, "rgba(61, 255, 240, 0.07)");
      aura.addColorStop(0.55, "rgba(76, 242, 126, 0.03)");
      aura.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = aura;
      ctx.fillRect(0, 0, w, h);

      const breathY = this._breath * 2.2;
      const yaw = d.head_yaw * 16;
      const pitch = d.head_pitch * 12;

      ctx.save();
      const figureScale = Math.min(w / 360, h / 414);
      ctx.translate(w * 0.5, h * 0.5);
      ctx.scale(figureScale, figureScale);
      ctx.translate(yaw * 0.7, -63 + pitch * 0.55 + breathY);
      ctx.rotate((yaw * Math.PI) / 480);

      this._drawBody(ctx, t);
      this._drawShoulders(ctx, t);
      this._drawNeck(ctx);
      this._drawHead(ctx, t);
      this._drawBrows(ctx, d);
      this._drawEyes(ctx, d, t);
      this._drawMouth(ctx, d, t);

      ctx.restore();

      // Very light film grain (no scanline cage)
      ctx.fillStyle = "rgba(255,255,255,0.015)";
      for (let i = 0; i < 40; i++) {
        const gx = (Math.sin(t * 3 + i * 12.7) * 0.5 + 0.5) * w;
        const gy = (Math.cos(t * 2.1 + i * 8.3) * 0.5 + 0.5) * h;
        ctx.fillRect(gx, gy, 1.2, 1.2);
      }

      if (!this.embedded) {
        ctx.fillStyle = "rgba(76, 242, 126, 0.45)";
        ctx.font = "600 11px system-ui, sans-serif";
        ctx.fillText("TAZVERA AI", 14, h - 28);
        ctx.fillStyle = "rgba(140, 150, 160, 0.65)";
        ctx.font = "10px system-ui, sans-serif";
        ctx.fillText("robot face · local", 14, h - 14);
      }
    }

    _drawBody(ctx, t) {
      // Full-body companion silhouette: articulated arms, torso and legs.
      const pulse = 0.5 + 0.5 * Math.sin(t * 1.1);

      const leg = ctx.createLinearGradient(0, 205, 0, 270);
      leg.addColorStop(0, "#17212a");
      leg.addColorStop(1, "#080d13");
      ctx.fillStyle = leg;
      ctx.beginPath();
      ctx.moveTo(-31, 205); ctx.lineTo(-8, 208); ctx.lineTo(-12, 263);
      ctx.quadraticCurveTo(-22, 270, -39, 265); ctx.lineTo(-35, 246); ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(8, 208); ctx.lineTo(31, 205); ctx.lineTo(35, 246);
      ctx.lineTo(39, 265); ctx.quadraticCurveTo(22, 270, 12, 263); ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "#0b1418";
      ctx.beginPath();
      ctx.roundRect(-43, 258, 34, 13, 6);
      ctx.roundRect(9, 258, 34, 13, 6);
      ctx.fill();
      ctx.strokeStyle = "rgba(61,255,240,0.35)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(-38, 264); ctx.lineTo(-16, 264);
      ctx.moveTo(16, 264); ctx.lineTo(38, 264);
      ctx.stroke();

      const torso = ctx.createLinearGradient(-48, 130, 48, 238);
      torso.addColorStop(0, "#1b2731");
      torso.addColorStop(0.48, "#101922");
      torso.addColorStop(1, "#080e15");
      ctx.fillStyle = torso;
      ctx.beginPath();
      ctx.moveTo(-48, 137);
      ctx.quadraticCurveTo(-42, 125, -25, 130);
      ctx.lineTo(25, 130);
      ctx.quadraticCurveTo(42, 125, 48, 137);
      ctx.lineTo(38, 224);
      ctx.quadraticCurveTo(0, 239, -38, 224);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "rgba(61,255,240,0.28)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      ctx.strokeStyle = "rgba(76,242,126," + (0.2 + pulse * 0.22) + ")";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-22, 164); ctx.quadraticCurveTo(0, 174, 22, 164);
      ctx.stroke();
      ctx.fillStyle = "rgba(61,255,240,0.75)";
      ctx.beginPath();
      ctx.roundRect(-8, 181, 16, 5, 2.5);
      ctx.fill();

      ctx.fillStyle = "#111b24";
      ctx.beginPath();
      ctx.moveTo(-48, 139); ctx.quadraticCurveTo(-72, 145, -79, 178);
      ctx.lineTo(-72, 218); ctx.quadraticCurveTo(-67, 226, -59, 218);
      ctx.lineTo(-57, 179); ctx.lineTo(-35, 158); ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(48, 139); ctx.quadraticCurveTo(72, 145, 79, 178);
      ctx.lineTo(72, 218); ctx.quadraticCurveTo(67, 226, 59, 218);
      ctx.lineTo(57, 179); ctx.lineTo(35, 158); ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = "rgba(76,242,126,0.45)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(-67, 183, 7, 0, Math.PI * 2);
      ctx.arc(67, 183, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = "#15232b";
      ctx.beginPath();
      ctx.roundRect(-74, 215, 17, 28, 7);
      ctx.roundRect(57, 215, 17, 28, 7);
      ctx.fill();
      ctx.fillStyle = "rgba(61,255,240,0.7)";
      ctx.beginPath();
      ctx.arc(-65.5, 245, 3, 0, Math.PI * 2);
      ctx.arc(65.5, 245, 3, 0, Math.PI * 2);
      ctx.fill();
    }

    _drawShoulders(ctx, t) {
      // Upper torso / shoulders — gives a body under the head.
      ctx.beginPath();
      ctx.moveTo(-118, 118);
      ctx.quadraticCurveTo(-100, 72, -52, 78);
      ctx.quadraticCurveTo(-8, 92, 0, 92);
      ctx.quadraticCurveTo(8, 92, 52, 78);
      ctx.quadraticCurveTo(100, 72, 118, 118);
      ctx.lineTo(130, 150);
      ctx.lineTo(-130, 150);
      ctx.closePath();

      const body = ctx.createLinearGradient(0, 70, 0, 150);
      body.addColorStop(0, "#121820");
      body.addColorStop(0.55, "#0a0e14");
      body.addColorStop(1, "#06080c");
      ctx.fillStyle = body;
      ctx.fill();

      // Collar / chest light seam
      ctx.strokeStyle = "rgba(61, 255, 240, 0.22)";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(-40, 96);
      ctx.quadraticCurveTo(0, 108 + Math.sin(t) * 1.5, 40, 96);
      ctx.stroke();

      // Shoulder edge highlight
      ctx.strokeStyle = "rgba(76, 242, 126, 0.12)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(-110, 120);
      ctx.quadraticCurveTo(-90, 80, -50, 82);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(110, 120);
      ctx.quadraticCurveTo(90, 80, 50, 82);
      ctx.stroke();
    }

    _drawNeck(ctx) {
      ctx.beginPath();
      ctx.moveTo(-16, 70);
      ctx.lineTo(-12, 88);
      ctx.lineTo(12, 88);
      ctx.lineTo(16, 70);
      ctx.closePath();
      const neck = ctx.createLinearGradient(0, 70, 0, 90);
      neck.addColorStop(0, "#151c24");
      neck.addColorStop(1, "#0c1118");
      ctx.fillStyle = neck;
      ctx.fill();
    }

    _drawHead(ctx, t) {
      // Smooth visor helmet — no thick outer rectangular border.
      ctx.beginPath();
      ctx.moveTo(-72, -8);
      ctx.bezierCurveTo(-86, -58, -48, -108, 0, -114);
      ctx.bezierCurveTo(48, -108, 86, -58, 72, -8);
      ctx.bezierCurveTo(82, 36, 58, 88, 0, 96);
      ctx.bezierCurveTo(-58, 88, -82, 36, -72, -8);
      ctx.closePath();

      const shell = ctx.createLinearGradient(-80, -110, 80, 100);
      shell.addColorStop(0, "#1a222c");
      shell.addColorStop(0.4, "#0e141c");
      shell.addColorStop(1, "#141b24");
      ctx.fillStyle = shell;
      ctx.fill();

      // Bevel — reads as solid metal, not a flat sticker
      const bevel = ctx.createLinearGradient(-80, -100, 60, 90);
      bevel.addColorStop(0, "rgba(255,255,255,0.10)");
      bevel.addColorStop(0.45, "rgba(255,255,255,0.02)");
      bevel.addColorStop(1, "rgba(0,0,0,0.25)");
      ctx.fillStyle = bevel;
      ctx.fill();

      // Soft rim light (not a hard border box)
      ctx.strokeStyle = "rgba(61, 255, 240, 0.28)";
      ctx.lineWidth = 1.25;
      ctx.stroke();

      // Inner face plate
      ctx.beginPath();
      ctx.moveTo(-54, 0);
      ctx.bezierCurveTo(-62, -42, -34, -78, 0, -82);
      ctx.bezierCurveTo(34, -78, 62, -42, 54, 0);
      ctx.bezierCurveTo(58, 32, 42, 72, 0, 78);
      ctx.bezierCurveTo(-42, 72, -58, 32, -54, 0);
      ctx.closePath();
      const plate = ctx.createRadialGradient(0, -5, 8, 0, 10, 85);
      plate.addColorStop(0, "#161e28");
      plate.addColorStop(1, "#090d12");
      ctx.fillStyle = plate;
      ctx.fill();

      // Reflection across the face plate
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const sheen = ctx.createLinearGradient(-40, -60, 50, 40);
      sheen.addColorStop(0, "rgba(120, 220, 255, 0)");
      sheen.addColorStop(0.45, "rgba(120, 220, 255, 0.08)");
      sheen.addColorStop(1, "rgba(120, 220, 255, 0)");
      ctx.fillStyle = sheen;
      ctx.fill();
      ctx.restore();

      // Crown energy arc
      const pulse = 0.45 + 0.55 * Math.sin(t * 2.0);
      ctx.strokeStyle = `rgba(61, 255, 240, ${0.2 + pulse * 0.35})`;
      ctx.lineWidth = 2;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-34, -88);
      ctx.quadraticCurveTo(0, -98 - pulse * 3, 34, -88);
      ctx.stroke();
    }

    _drawEyes(ctx, d, t) {
      const blink = clamp(d.eye_blink, 0, 1);
      const gx = clamp(d.eye_gaze_x, -1, 1) * 8;
      const gy = clamp(d.eye_gaze_y, -1, 1) * 5.5;
      const eyeY = -14 + gy * 0.25;
      const openH = lerp(13, 1.1, blink);

      const drawEye = (cx) => {
        // Deep socket
        ctx.beginPath();
        ctx.ellipse(cx, eyeY, 20, 15, 0, 0, Math.PI * 2);
        ctx.fillStyle = "#03060a";
        ctx.fill();

        // Aperture ring
        ctx.strokeStyle = "rgba(61, 255, 240, 0.4)";
        ctx.lineWidth = 1.35;
        ctx.stroke();
        ctx.beginPath();
        ctx.ellipse(cx, eyeY, 17.5, 13.5, 0, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(20, 80, 80, 0.5)";
        ctx.lineWidth = 0.8;
        ctx.stroke();

        ctx.save();
        ctx.beginPath();
        ctx.ellipse(cx, eyeY, 18, openH, 0, 0, Math.PI * 2);
        ctx.clip();

        // Iris field
        const iris = ctx.createRadialGradient(
          cx + gx,
          eyeY + gy,
          1,
          cx + gx * 0.3,
          eyeY,
          16
        );
        iris.addColorStop(0, "rgba(230, 255, 252, 0.98)");
        iris.addColorStop(0.25, "rgba(80, 255, 240, 0.9)");
        iris.addColorStop(0.55, "rgba(40, 200, 180, 0.55)");
        iris.addColorStop(1, "rgba(10, 40, 40, 0.15)");
        ctx.fillStyle = iris;
        ctx.beginPath();
        ctx.ellipse(cx + gx, eyeY + gy, 11, Math.max(openH * 0.75, 1.2), 0, 0, Math.PI * 2);
        ctx.fill();

        // Pupil core
        ctx.fillStyle = "rgba(2, 10, 12, 0.85)";
        ctx.beginPath();
        ctx.ellipse(
          cx + gx * 1.1,
          eyeY + gy * 1.1,
          3.2,
          Math.max(openH * 0.28, 0.8),
          0,
          0,
          Math.PI * 2
        );
        ctx.fill();

        // Specular dot — makes it feel "looking"
        ctx.fillStyle = "rgba(255,255,255,0.85)";
        ctx.beginPath();
        ctx.ellipse(cx + gx - 3.5, eyeY + gy - 3.2, 2.6, 1.7, -0.4, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "rgba(255,255,255,0.35)";
        ctx.beginPath();
        ctx.ellipse(cx + gx + 4, eyeY + gy + 2, 1.4, 1, 0.3, 0, Math.PI * 2);
        ctx.fill();

        ctx.restore();

        // Upper lid shadow when partially closed
        if (blink > 0.05) {
          ctx.fillStyle = `rgba(3, 8, 12, ${0.25 + blink * 0.5})`;
          ctx.beginPath();
          ctx.ellipse(cx, eyeY - openH * 0.55, 17, 4 + blink * 3, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      };

      drawEye(-27 + gx * 0.12);
      drawEye(27 + gx * 0.12);

      // Occasional life flicker
      if (blink < 0.12 && Math.sin(t * 7.5) > 0.997) {
        ctx.fillStyle = "rgba(200,255,250,0.06)";
        ctx.fillRect(-50, eyeY - 14, 100, 28);
      }
    }

    _drawBrows(ctx, d) {
      const raise = clamp(d.brow_raise, -1, 1);
      const y = -36 - raise * 9;
      const curve = raise >= 0 ? -7 - raise * 5 : 3 - raise * 2;
      ctx.strokeStyle =
        raise < 0 ? "rgba(255, 130, 110, 0.6)" : "rgba(61, 255, 240, 0.65)";
      ctx.lineWidth = 2.4;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-44, y + 2);
      ctx.quadraticCurveTo(-26, y + curve, -10, y);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(10, y);
      ctx.quadraticCurveTo(26, y + curve, 44, y + 2);
      ctx.stroke();
    }

    _drawMouth(ctx, d, t) {
      const open = clamp(d.mouth_open, 0, 1);
      const width = lerp(16, 30, open);
      const height = lerp(2.2, 12, open);
      const y = 42;
      const pulse = 0.75 + 0.25 * Math.sin(t * (2.5 + open * 7));

      // Soft cavity behind the slit
      ctx.beginPath();
      ctx.roundRect(-width - 2, y - height / 2 - 1, (width + 2) * 2, height + 2, height);
      ctx.fillStyle = "rgba(0, 0, 0, 0.55)";
      ctx.fill();

      // Light aperture
      ctx.beginPath();
      ctx.roundRect(-width, y - height / 2, width * 2, height, height * 0.9);
      const g = ctx.createLinearGradient(-width, y, width, y);
      g.addColorStop(0, "rgba(40, 180, 170, 0.2)");
      g.addColorStop(0.5, `rgba(190, 255, 245, ${0.4 + open * 0.45 * pulse})`);
      g.addColorStop(1, "rgba(40, 180, 170, 0.2)");
      ctx.fillStyle = g;
      ctx.fill();

      // Subtle corner accents when speaking
      if (open > 0.15) {
        ctx.strokeStyle = `rgba(76, 242, 126, ${0.2 + open * 0.25})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(-width, y);
        ctx.lineTo(-width - 4, y + 2);
        ctx.moveTo(width, y);
        ctx.lineTo(width + 4, y + 2);
        ctx.stroke();
      }
    }
  }

  global.Robot2050Face = Robot2050Face;
})(typeof window !== "undefined" ? window : globalThis);
