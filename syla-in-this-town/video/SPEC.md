# SYLA — In This Town, Episode 1: "Everybody knows 24"

GOAL:    the viewer watches for the story, likes the quiet guy in black, and leaves remembering SYLA and 24.
OUTPUT:  HyperFrames, 1080 x 1920, 30 fps (shots rendered in Blender 4.0 Eevee at 720x1280, 24 fps, lanczos-upscaled).
TIME:    ~109 s. 47 shots + 4.4 s end card. No music bed yet (no source in this environment); voice is the clock.

LOOK:    a low-poly blocky toy town in full sun: grass #58b947, asphalt #3b4150, sky #5aa8f5→#cfe8ff, warm sun #fff1d6
         at 48°, soft shadows, AO 1.2. Houses in 8 saturated colours. Finale at sunset (#ffb36b→#2d2f6e, sun #ffa257).
         The hero is the only black thing in the colourful town: tracksuit #141416 with SYLA red #d4141c graphics
         traced 1:1 from the outfit reference (vertical SYLA front left + right trouser leg + outer side, 24 on the chest
         and back pocket, signature on the back and left thigh).
         Type: captions Nunito 900, 96–132 px, white with a 16 px #111 stroke, one word at a time; the hero's words
         SYLA-red; the narrator warm white #fff6d8. Title Archivo Black 96–104 px with the 24 mark. End card on #0b0b0c.
OBJECTS: hero (yellow head, big black curls, black shades, gold chain), best friend (orange hoodie, red backwards cap),
         rich guy (purple blazer, white lapels, gold crown, gold car), the girl (pink star tee, ponytail), shop owner
         (chef hat, mustache, apron), the kid (blue tee, green cap; later all black with shades), Leo (green tee).
MOTION:  cuts only (as in the references). Camera moves are slow pushes / tracks, sine in-out. Characters: walk
         cycles keyed per frame, offset blinks, idle breathing, lip flaps driven by each voice file's envelope.
         Captions pop at back.out(2.4) in 0.09 s.
SHOTS:   see blender/shots.py (one docstring per shot) and video/edit.json (where each sits in the edit).
BANNED:  dark void grounds outside the end card; glow, flares, particles; logos redrawn or restyled; the outfit
         changing between shots; text drifting while read; the logo docked in a corner.
QA:      0 s title readable on frame 0; 3.4–8 s cuts land on "Some"; 18 s chest close-up shows 24 sharp;
         every dialogue line's mouth flaps start with its voice; 103 s orbit shows front/side/back; end card on impact.
