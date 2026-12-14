# ANNO 7777 / 银河帝国 — Orbital Ascent

The two-minute revision is a continuous Blender camera move from the engraved screw to the actual freighter and berth, through the R5 canyon city, out past the night-side ignition, past the Helios fleet and collector, and into the spiral galaxy. The earlier film is kept separately.

**2560 × 1072 · 24 fps · 2,880 frames · 120.000 s.** The score is the full 120.000 s of **Orbital Ascent (2)**. The performance was selected for its distinct early attacks and sustained final build. Its level has 0.9 dB of headroom added for encoding; the timeline, pitch, and timing of the performance are preserved. There is no dialogue. All film images are rendered in Blender from geometry, volumes and shader nodes. The only external visual reference was ESO/S. Brunier, [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/), consulted for the star brightness distribution and broken dust lanes. No pixels from the photograph are used in the film.

| Time | Picture cue |
| --- | --- |
| 00:00 | 7777 under a moving reflection |
| 00:14.16 | Sill and its isolated berth |
| 00:24–00:31.70 | Cloud deck opens into the R5 canyon |
| 00:42–00:49 | Sill threads the bridges and climbs |
| 00:55–00:59.59 | Atmosphere gives way to the orbital arc |
| 01:06.54 | A single connection lights the city network |
| 01:20–01:28 | Fleet resolved in foreground, middle and distant ranks |
| 01:29.97–01:34.67 | Inner light trap clears and the outer shells uncover the star |
| 01:49.85 | The collector sits in the spiral arm as it comes into view |
| 01:53–02:00 | The title settles over the moving galaxy |

### Geometry checks

The previous cut placed the hero Sill at the radii used by the ring's outer truss and deck details. The telescope arm also reached into the hull as it extended. At the old 35-second frame the offending parts produced 3,978 intersecting triangle pairs (arm 3,158, truss 380, fittings 440). These are geometric surface intersections, not image occlusion.

The hero berth is now placed outside the ring's solid structure, with new supports below the ship and an independent route out. Across 133 checked poses, the smallest test gap along a separating axis was 0.002803 ring radii. The route through the canyon was checked at 625 poses against the actual triangles of the R5 wall, bridges, and cantilevered structures. The audited passes have no reported surface intersections. The new fleet has eight spacecraft classes. Fifteen detailed ships fly ahead of 233 mid-distance vessels across eight squadrons. The 30,628 near and middle hull pairs were checked as swept enclosing spheres with positive separation. The optical distance tier uses 7,092 tiny three-dimensional engine emitters across 14 wings. The collector has 8,000 outer, 2,880 middle and 1,280 inner tile meshes on 960 articulated cassettes. The report covers the moving cassette-to-cassette checks at eight sampled moments, with the nested hinge hardware handled as mounted mechanical parts.

The checks are targeted to the visible sources of interpenetration. The berth audit includes the ship against nearby station meshes and docked ship pairs; the city audit covers the hero against the authored canyon solids. The far engine tier and deliberately assembled seams within a ship or station module are outside the moving hull collision audit. See the [berth image comparison](QA/Berth%20before%20and%20after.jpg) and JSON records in `QA` for the sample ranges, candidate counts, and minimum tested margins.

### Rebuild

The original R5 shot is the design and camera reference for the local city chart. `src/legacy/canyon2.py`, `city.py`, `avenue.py` and `route.py` preserve its authored structures and motion guides; the new driver renders them in Cycles in the same frame coordinate system as the other charts. The Blender scene references no external picture files. `src/flight.py` defines timing and the world-space path. `src/dock.py`, `fleet.py` and `dyson.py` contain the clearance, fleet and collector modeling. `src/sky.py` controls the faint galactic band, dust, spectral color and metered stellar exposure. The numerals and title use modeled geometry and the supplied font outlines.

Run from this folder with Blender 5.3 and FFmpeg with libx264 and zscale. Use `--device CPU` when making stills without an NVIDIA card. The complete 16-bit scratch sequence needs about 45 GiB. The render helpers resume already written frames. Each span in the script below is half open; section files are only work and export boundaries for the same camera.

```bash
blender -b --factory-startup -t 8 --python-exit-code 83 -P src/render.py -- \
  --device CPU --threads 8 --width 960 --height 402 --samples 8 --depth 8 \
  --output scratch --times 2.2,16,32.2,46,71.3,86,95.8,116

bash render_segment.sh A 0:552 28 7 .035
bash render_segment.sh B 552:1320 15 8 .060
bash render_segment.sh C 1320:1848 25 7 .039
bash render_segment.sh D 1848:2448 23 7 .045
bash render_segment.sh E 2448:2880 19 8 .050
bash encode_segment.sh A 0 552
bash encode_segment.sh B 552 1320
bash encode_segment.sh C 1320 1848
bash encode_segment.sh D 1848 2448
bash encode_segment.sh E 2448 2880
bash mux.sh encoded '/path/to/Orbital Ascent (2).mp3'

mkdir -p scratch
blender -b --factory-startup -t 4 --python-exit-code 83 -P src/audit.py -- \
  --case berth --output scratch/berth.json
blender -b --factory-startup -t 4 --python-exit-code 83 -P src/audit.py -- \
  --case city --output scratch/city.json
blender -b --factory-startup -t 4 --python-exit-code 83 -P src/audit.py -- \
  --case fleet --output scratch/fleet.json
blender -b --factory-startup -t 4 --python-exit-code 83 -P src/audit_collector.py -- \
  --output scratch/collector.json
```

`verify.py` decodes every video timestamp, compares the source and final soundtracks, and records the delivery checksum. `range_qc.py` measures and visualizes changes across neighboring frames for reviewing the moving picture.
