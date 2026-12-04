# Synthetic CD19 schematic video

The 26-second, 1920 x 1080, 24 fps silent video compresses 120 simulated minutes into a 20-second progression with two initial and four final seconds held. Three panels show reference, fewer encounters and lower effective elimination, using the fixed first seed 7300 from the documented 128-run campaign. No seed was chosen for a visually preferred outcome.

Pale objects are living targets, blue objects are free effectors, scenario-colored effectors and target outlines indicate currently engaged pairs. Brief expanding outlines mark simulated killing events; dim dots thereafter indicate eliminated targets. These dots are graphical placeholders, not physical corpses or a debris-persistence model. Effectors are placed next to their partners when engaged and in the lower row when free. Their displayed jumps are symbolic state changes, not measured or simulated trajectories. All target positions are decorative and fixed; this is not a spatial simulation or anatomical image.

Counts and pair states replay the verified C++ event histories. All three complete source histories are independently validated and final displayed target counts are checked against campaign output. The bottom curves show 32-run means with 10–90% run ranges, rather than the single realization above. Frame sampling may omit short contacts; the renderer processes every event, but the video cannot display all brief events at this speed.

The constant-rate, well-mixed and complete-observation assumptions remain those of docs/cd19_collaboration_demo.md. The closing text states the recognition/killing ambiguity. No biological calibration, spatial validation or marker-delay inference is claimed.

```sh
python3 python/render_cd19_schematic.py results/cd19_collaboration_demo_20261029_v2 results/my_new_video
```

Output must be a new directory. The renderer requires ffmpeg, NumPy and Pillow; source and video hashes, selected source hashes and campaign manifest hash are recorded in video_manifest.json. Frames 0, 288 and 615 are saved for visual review. No simulator code changed. C++ build and 166 GoogleTest passed.
