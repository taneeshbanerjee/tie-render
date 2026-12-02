# tie-render

The cloud render farm for the YouTube channel **Tech Inside Everything**: free GitHub Actions machines render the Blender 3.6 shots overnight, one job per shot (up to 20 at once). They run on CPU with software OpenGL.

- `Videos/<NN> - <Title>/`: only what the 3D render needs (Blender scripts, 3D models, textures, timings).
- `queue.txt`: which videos/shots to render. Pushing a change to it starts the workflow.
- Results: each shot's mp4 and its timing are attached to the Release `render-<NN>`.

Music, voice and finished videos are not stored here.
