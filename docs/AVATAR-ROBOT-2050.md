# Tazvera Avatar — Robot 2050 Face

## Intent

The companion face is **not** a human 3D likeness and **not** a Ready Player Me
head. It is a **futuristic 2050 robot visor face**: clean chassis, luminous
eyes, minimal mouth aperture, soft accent glow.

This is a presentation skin. It does not change what the companion knows,
does not store biometrics, and does not claim emotion recognition.

## Look (design direction)

- Silhouette: rounded shield / visor head, slightly wider than tall
- Surface: dark matte alloy (`#0a0e12`) with subtle edge specular
- Accents: cyan → mint energy line (`#3dfff0` / `#4CF27E`)
- Eyes: twin elongated LED apertures; gaze shifts iris glow, not plastic eyeballs
- Mouth: single horizontal light slit; open amount drives slit height / brightness
- Brows: thin energy arcs above the visor eyes (raise / furrow)
- Head: small yaw / pitch of the whole chassis
- Atmosphere: soft vignette, faint scan-line, no skin, no hair, no teeth

## Data flow

1. `/vision/movement` or cue payload → `map_movement_to_avatar_state`
2. `AvatarRenderState` numbers (gaze, blink, mouth, brow, head)
3. `static/robot2050/` canvas renderer applies those numbers to the robot face
4. Optional `visual_style: "robot_2050"` selects this skin (default for new UI)

## What this is not

- Not face recognition
- Not a photoreal human
- Not a downloaded CDN model
- Not proof of a physical robot body

## Files

- `static/robot2050/index.html` — page shell
- `static/robot2050/robot_face.js` — procedural robot face renderer
- `avatar.py` — `VISUAL_STYLES` registry (`robot_2050`)
