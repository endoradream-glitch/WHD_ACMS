# তোমায় পেয়ে পেয়ে হারালাম আমায় — Paper Cut-out Animation Plan (draft 1)

## 1. What this song is about

**Title meaning:** "I kept finding you, again and again, and in finding you I lost myself."
This is a bittersweet love song. The feeling is longing and surrender, with a
sense of being pulled away from yourself by someone you can't hold on to.

The picture should carry that tension: the lead keeps reaching for a memory, and
the memory keeps arriving and leaving.

**Lyrics:** not yet transcribed (see section 7). Every section below is labelled
by its measured energy, not by lyric lines, so it is a structure to confirm.

## 2. Song structure (measured from the MP3)

Measured from the file: 5:23 long (323.5 s), 320 kbps, no embedded lyrics or tags.
Loudness and brightness were measured over time. Section names are inferred.

| Time | Measured behaviour | Likely role (to confirm) |
|---|---|---|
| 0:00 – 0:30 | Quiet, sparse (about −18 dB average) | Intro |
| 0:30 – 1:00 | Builds, small dip near 0:35 | Verse 1 |
| 1:00 – 2:20 | Brighter (spectral centre about 2.9–3.0 kHz), steady | Chorus / main hook |
| 2:20 – 2:40 | Short breath dip | Interlude |
| 2:40 – 4:30 | Steady and fullest, peak brightness near 4:00 | Verse 2 → big chorus |
| 4:30 – 4:50 | Clear drop to about −21 dB | Break / bridge |
| 4:50 – 5:20 | Strong return, brightness falls after 5:00 | Final chorus → outro |
| 5:20 – 5:23 | Fade out | Outro |

**Tempo:** an onset-based estimate gives about **144 BPM**. It could be 72 BPM
(half-time), which is common in slow Bengali ballads. Confirm by tapping the beat
in an editor before locking any timing. Until then, use a bar grid at 72 BPM
(one bar = 3.3 s) and check it against the drums or guitar.

## 3. Concept

**Medium:** layered paper cut-out animation, shot on twos (every second frame
held), with paper texture, soft shadows between layers and warm lamplight.

**Place:** a river ghat (stone steps down to the water) at dusk. It suits the
longing and the sense of something drifting away. Change this if you have a
different place in mind.

**Characters:**
- **Lead:** the person who is searching and then lost. Shown in a simple, graceful
  silhouette-style figure. Clothing can be adjusted to your choice.
- **Memory (the one you found):** a second figure that appears and disappears.
  It is cut from a *separate, lighter paper* so it reads as a memory and not as
  a physical person. It only steps fully into the scene on the chorus.

**Core visual idea:** the memory figure is the "peye" (found), and it comes
apart into drifting paper strips on the "haralam" (lost) moments. The lantern is
the thread that runs through the whole film: it lights when the lead finds
hope and goes dim when the lead loses it.

## 4. Layer breakdown: background, props, characters

Each element is its own cut-out so it can move independently. Export every
piece as a PNG with transparency, named as shown. Keep a pivot point on every
joint and prop.

### 4a. Background and setting (back to front, with parallax depth)

| File | Depth (parallax) | Contents |
|---|---|---|
| `bg_01_sky.png` | 0.2 | Dusk sky gradient, very slow drift, a few stars |
| `bg_02_moon.png` | 0.3 | Moon (can be swapped for a rising glow at the chorus) |
| `bg_03_far_skyline.png` | 0.4 | Silhouetted rooftops and a temple spire, far away |
| `bg_04_river.png` | 0.6 | Water with wave strips (split into 3 pieces so the waves move separately) |
| `bg_05_ghat_steps.png` | 1.0 | Stone steps down to the water (main ground layer) |
| `bg_06_near_trees.png` | 1.3 | Foreground branches or reeds (framing, moves fastest) |
| `bg_07_paper_texture.png` | fixed | Overlay of paper grain across all layers |

### 4b. Props (each separate, with its own pivot and motion)

| File | Prop | Motion idea |
|---|---|---|
| `prop_lantern_body.png` | Hanging lantern | Swings slightly on each beat, pivots at the top |
| `prop_lantern_flame.png` | Flame (lit/unlit versions) | Switches on at the start of Verse 1, flickers on each chorus, goes out at the end |
| `prop_boat.png` | Small wooden boat | Drifts slowly across the river during the intro |
| `prop_flower_garland.png` | Flower garland (malla) | Lifts toward the lead on the first chorus line |
| `prop_paper_leaf_01…05.png` | Falling leaves / paper strips | Drop on the 2:20 breath and dissolve the memory at the end |
| `prop_bench_or_steps_ledge.png` | Ledge the lead sits on | Static, used for the intro pose |

### 4c. Characters (jointed, cut in pieces so each joint can rotate)

**Lead**

| File | Part | Joint |
|---|---|---|
| `char_lead_head.png` | Head | Neck pivot |
| `char_lead_hair.png` | Hair, separate so it can sway | Head pivot, extra physics |
| `char_lead_torso.png` | Torso | Hip pivot |
| `char_lead_upper_arm_L/R.png` | Upper arms | Shoulder pivots |
| `char_lead_forearm_L/R.png` | Forearms | Elbow pivots |
| `char_lead_hand_L/R.png` | Hands (open, reaching, closed) | Wrist pivot |
| `char_lead_anchal.png` | Scarf or dupatta/anchal | Flutters on beats, separate physics layer |
| `char_lead_thigh_L/R.png`, `char_lead_shin_L/R.png`, `char_lead_foot_L/R.png` | Legs | Knee and hip pivots |

**Memory (the one found)**

Same joint structure as the lead, on a **lighter, semi-transparent paper**
(`char_memory_*.png`, with a 70% opacity layer). It shares the lead's
rig so the same poses can be reused, plus a `char_memory_fragment_01…12.png`
set of torn pieces used for the dissolve on the "lost" moments.

## 5. Storyboard (timed to the measured structure)

| # | Time | Section | Background | Props | Characters | Motion |
|---|---|---|---|---|---|---|
| S01 | 0:00–0:30 | Intro | Dusk sky, steps, river | Lantern **unlit**, boat drifting | Lead seated on steps, still | Only river and boat move. Slow push-in. |
| S02 | 0:30–1:00 | Verse 1 | Moon rises a little | **Lantern lights** on the first beat | Lead stands and takes a few steps | Lead's head and anchal move on the beat |
| S03 | 1:00–1:40 | Chorus 1 | Camera push-in, glow behind | Garland lifts | **Memory figure appears** (fade in, from paper fold) | Both sway; memory's hands reach toward lead |
| S04 | 1:40–2:20 | Chorus continues | Parallax drift | Boat crosses the river | Lead and memory face each other | Lantern flickers on each chorus phrase |
| S05 | 2:20–2:40 | Breath | **Freeze** all layers | One paper leaf falls | Lead still | Single leaf drops, nothing else |
| S06 | 2:40–3:40 | Verse 2 | Skyline shifts slightly | Lantern steady | Lead and memory walk toward each other on the steps | Walk cycle, 2 steps per bar |
| S07 | 3:40–4:30 | Big chorus | Moon brightest | Garland and lantern swing fully | Both figures in the middle of the frame, arms raised | Full motion, widest framing |
| S08 | 4:30–4:50 | Break | Dim, cooler light | Lantern dims | **Memory peels away** into torn paper pieces | Lead alone, reaching out |
| S09 | 4:50–5:20 | Final chorus | Warm light returns | Lantern relights | Memory returns once, then dissolves again | The "lost" image: fragments drift off the top edge |
| S10 | 5:20–5:23 | Outro | Dark | Lantern **goes out** | Lead, bowed | Fade to silhouette |

## 6. Sync gimmicks (visual moments that match the music)

1. **Lantern on the first beat of Verse 1** (about 0:30): the lantern lights up on the downbeat.
2. **Memory fold-out at the first chorus** (about 1:00): the memory figure opens from a folded paper shape on the chorus downbeat.
3. **Single leaf at the breath** (2:20): one leaf falls during the silence. It is the first sign of loss.
4. **Dissolve at the break** (4:30): the memory figure splits into paper strips on the drop.
5. **Lantern out on the last note** (5:20–5:23): the final shot holds on darkness.

Each gimmick should line up with a clear change in the sound. Check each one against a real transient.

## 7. Lyrics and sync (what I need from you)

I could not transcribe the Bengali lyrics: the speech model's download host is
blocked from this environment, so I can't get an automatic transcript.

To finish the lyric-level plan, please send **one** of:
- the Bengali lyrics as text (I'll map each line to the timeline by listening
  to the measured structure and your timings), or
- a timed lyric file (`.lrc` or `.srt`), which lets me place every line exactly.

Once I have the lyrics, the next draft will:
- put each line on the storyboard, with the image it gets,
- mark which lines are the "found" and "lost" lines for the gimmicks in section 6,
- check that the chorus in section 5 is really the chorus.

## 8. Production plan

1. **Confirm the song structure and tempo** (section 2) and send the lyrics (section 7).
2. **Make the paper assets** from the list in section 4: draw or scan each piece
   on a clean white background, cut it out and save it with transparency.
   Digital is fastest. Use a 2D animation tool (e.g. After Effects with a puppet
   rig, Toon Boom or Krita with separate layers). For a real paper look, shoot
   the physical cut-outs on a stop-motion rig.
3. **Rig the characters** with pivots on each joint (section 4c).
4. **Animate section by section** in the order of the storyboard, one section at
   a time, with a review after each.
5. **Add depth and light:** parallax layers, lantern glow, paper grain (`bg_07`).
6. **Sync pass:** place the gimmicks from section 6 on the confirmed beats.
7. **Export:** 16:9 for the full song (about 5:23), and a 9:16 cut of the first
   chorus and the memory fold-out (about 30–45 s) for Reels and Shorts.

**Size check:** the full song at 12 fps on twos, 1920×1080, is about 4,000 frames of
drawn artwork. Plan for the layers above to be reused across scenes.

## 9. Decisions still open (your call)

- **Place:** river ghat at dusk (proposed), or another place you have in mind?
- **Characters:** appearance and clothing for the lead and the memory. Should
  they be cast as a man and a woman, or left abstract?
- **Voice:** does the song have a singer you want shown? Shown as a figure or
  kept off screen?
- **Format:** full song in 16:9 only, or also the 9:16 short cut?
- **Medium:** digital cut-outs (faster) or physical paper stop-motion (more
  handmade)?

## 10. What is not included

- No lyrics text is reproduced in this document.
- No audio was modified or re-encoded.
- The section names and tempo are measured estimates, not confirmed by listening
  to the lyrics.
