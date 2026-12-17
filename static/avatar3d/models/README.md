# Put your avatar model here

The page loads `avatar.glb` from this folder. If the file is missing, the page
says so plainly instead of showing an empty canvas.

## Export from Ready Player Me (easiest)

1. Go to readyplayer.me → create an avatar → **Next** → **Download**.
2. Choose **glTF (.glb)** and **Include full body**.
3. Rename the downloaded file to `avatar.glb` and put it in this folder.

## Export from VRoid Studio

1. VRoid Studio → **Export** → **VRM**.
2. Save as `avatar.vrm` in this folder (VRM is glTF underneath, so the same
   loader reads it).

Either file works; `avatar.glb` is looked up first.
