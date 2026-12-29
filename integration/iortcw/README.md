# Return to Castle Wolfenstein integration

This builds the accessibility mode into **iortcw**, the open-source
engine of Return to Castle Wolfenstein, so the game's single-player
campaign can be played with a screen reader. Only the campaign (`SP/`)
is changed; iortcw's multiplayer (`MP/`) is left as it is.

Base commit: [`iortcw/iortcw@438e7d4`](https://github.com/iortcw/iortcw/commit/438e7d413b5f7277187c35b032eb0ef9093ae778)
("All: Fix compilation on FreeBSD", May 2024, the newest commit).

Like the other integrations, this is a series of patches rather than a
fork. Apply them in order; each depends on the ones before it.

## Licence

iortcw is under the GNU General Public License, version 3, with id
Software's additional terms (`SP/COPYING.txt`). These patches, and the
engine built from them, are under the same licence. The game's own data
- its pk3 files - is not, and is never in a download: the player brings
their own.

## Why this is its own integration

RTCW is the game Enemy Territory grew from, and its menus are the same
`ui_shared.c` ancestor No Quarter's are, so the menu speech follows
`integration/noquarter/` closely. The campaign is different from either:
there are no teams or classes, the player is alone against the AI, and
the mission comes as a briefing, objectives in a notebook, and
cutscenes. And since the campaign runs its game module in the player's
own game, and iortcw is the engine, the download is the whole game
engine with the mode built in, not a mod for another engine.

The accessibility library (`src/accessibility/`) is used unchanged, and
gained two things for this: `ETA_Speech_SayLong`, which says a page too
long for one line as a run of sentences, and `ETA_SPEECH_LOG`, which
copies every line spoken to a file, for testing a build where there is
no one to listen.

## Building

```sh
release/build-iortcw.sh --out out --version rtcw-test-1 [--mac-app iowolfsp.app.tar.gz]
```

It clones iortcw at the commit in `base.txt`, checks it, applies these
patches and cross-compiles for 64-bit Windows with mingw-w64. On a Mac,
`release/build-iortcw-mac.sh` builds the same for Apple Silicon and Intel
and joins them into one `iowolfsp.app` with iortcw's own
`make-macosx-app.sh`; given that, the first script packs a Mac download
too. `.github/workflows/rtcw-test.yml` runs both on every change and
publishes the result as a prerelease, `rtcw-test-N`.

By hand, for Linux:

```sh
git clone https://github.com/iortcw/iortcw
git -C iortcw checkout 438e7d413b5f7277187c35b032eb0ef9093ae778
for p in integration/iortcw/*.patch; do git -C iortcw apply "$PWD/$p"; done
make -C iortcw/SP FEATURE_ACCESSIBILITY=1 ETA_SOURCE_DIR="$PWD"
```

## 0001: build the accessibility mode into cgame and ui

- `SP/Makefile`: `FEATURE_ACCESSIBILITY=1` and `ETA_SOURCE_DIR`, the
  checkout of this repository. When on, the library's files are built
  once, with the game modules' flags, and linked into `cgame` and `ui`,
  each its own copy; on the Mac with the Objective-C speech and its
  frameworks, on Windows with the COM and WinHTTP libraries.
  `ETA_RELEASE_VERSION` names the build.

## 0002: say the menus

In `SP/code/ui/`, the No Quarter menu speech, ported:

- Each control says its name and its setting as the keyboard lands on
  it, and a change of setting says the new value. iortcw already lets
  the keyboard change yes-no and choice settings; a slider's arrow keys
  now move in round steps.
- Text boxes say their contents, each character typed or deleted, and
  the characters the cursor passes; Enter starting and ending the
  editing says so. The save game's name box included.
- The saved games list reads each save: its name, the mission and part
  it was saved in, and when.
- Each menu says what it is as it opens ("Main menu", "New game. Choose
  a skill level", "Game paused. In-game menu"), and a popup is read
  whole: the quit question, the error message.
- Pages of reading - the notebook, the clipboard, the books, the
  credits - are read as they open. F7 reads whatever screen is on top.
  The notebook's page corners, drawn as pictures with no words, are
  "Previous page" and "Next page", and a page turned is read
  (`Script_NotebookShowpage`).
- **The briefing.** Before each mission the game shows its objectives
  and orders and waits for a click on an arrow that only appears under
  the mouse pointer, and the engine (`client/cl_keys.c`) ate every key
  but the mouse button there. Now the page is read as it opens - the
  map's mission and part, the objectives, the orders - and Enter starts
  the mission. Before a cutscene map, the page says it is a cutscene and
  how to skip it.
- F6 repeats, F7 reads the screen, F8 stops: the menus take every key
  and run no binds, so the ui looks up the key's own bind and answers
  the mod's commands itself. The keys are offered once, on keys the
  stock config leaves free (`eta_bindsInstalled`).
- The console opening and closing before a game.

## 0003: say the game

A new file, `SP/code/cgame/cg_accessibility.c`, built only with
`FEATURE_ACCESSIBILITY`; the game's own files call into it from marked
hooks (`CG_Init`, `CG_Shutdown`, `CG_DrawActiveFrame`,
`CG_ConsoleCommand`, `CG_CenterPrint`, `CG_ItemPickup`).

- **F1** (`accessibilityStatus`): health, armor, the weapon in hand and
  its ammunition as the HUD counts it, keys and items carried, and how
  many objectives are done.
- **F2** (`accessibilityObjectives`): each objective, with whether it is
  done. The words are the mission's own: the briefing page's objectives
  file, found in `ui/briefing.menu` beside the map's name, one objective
  to a paragraph, matched to the `g_objective1` to `8` cvars the game
  sets as each is met. F7 in a mission says the same.
- **As it happens**: the weapon changed to and its ammunition; health
  falling past 75, 50 and 25, and dying; what was picked up and how
  much, in the names `text/pickupnames.txt` gives; what the crosshair
  is on when it is something to use (the server's cursor hint: door,
  locked door, ladder, button, alarm, the way out and whether the
  objectives allow it yet); each objective done, by name; a new
  notebook page; what the game prints mid-screen; a cutscene starting
  and ending; the console opening and closing.
- F6 and F8 work in a mission, and hand over to the menus when one is
  open, as in the other modes.

Getting around came in 0010.

## 0004: build on today's Mac

The zlib iortcw bundles, and the copy inside its freetype, take
`TARGET_OS_MAC` to mean classic Mac OS: they define `fdopen` away and
leave out the `Byte` type. Today's macOS SDK defines `TARGET_OS_MAC` on
every Mac, so the build stopped with errors. Only `MACOS`, the classic
Mac's own define, is tested now (`zlib-1.2.11/zutil.h`,
`freetype-2.9/src/gzip/zutil.h` and `ftzconf.h`).

## 0005: keep the campaign going past an unknown weapon name

- `game/bg_animation.c`: a weapon an animation script names that the
  weapon list does not hold is passed over with a warning in the console,
  where it stopped the game with "BG_IndexForString: unknown token". On
  the tester's Mac, choosing a skill level stopped the campaign at once,
  at line 10 of the player's own script (his pistols), with the same files
  Linux and a Mac test of the lookup read without complaint.
- `game/bg_misc.c`: `ammoTable` is sized to every weapon. It stopped five
  short, and `Fill_Clip`, run for every weapon as each character of a
  cutscene is spawned, read past its end (found with AddressSanitizer);
  what lies there differs from one build and machine to the next.

## 0006: say what the game could not find, and carry on

On the tester's Mac, with only RTCW's own files, escape1 then stopped as
it started with "RegisterItem: NULL": a weapon an AI script gives
(`giveweapon weapon_luger` and the like) was not found. Linux, and a
Mac test linking the game module's own objects, find every one.

- `game/ai_cast_script.c`: a weapon the script gives that is not found
  is passed over with a warning, not a fatal error.
- That warning, and the animation scripts' from 0005, also go into the
  cvar `eta_problem`: what was not found, its length in letters, and
  where. `cgame/cg_accessibility.c` says it once, "Problem: ...", so a
  tester who cannot read the console can pass it on.

## 0007: find the objectives on any machine

On the tester's Mac, F2 said there were no objectives for escape1, where
Linux reads both. `cgame/cg_accessibility.c` now looks harder:

- The map's name comes from the server, else the `mapname` cvar, without
  a `maps/` folder or `.bsp` ending.
- The map's page in `ui/briefing.menu` is matched letter by letter in
  the file itself.
- If the menu still names no page for the map, a table of the
  campaign's 26 maps names it, as the menu does (escape1 is
  `text/EnglishUSA/m1_l1_br_p1a.txt`).
- Asking again, F1 or F2, looks again if nothing was found the first
  time.
- When none are found, F2 says why: the map's name and its length,
  the menu's size and how many map pages it holds, or the objectives
  file that could not be read. A tester can pass that on.

## 0008: say a page as one line

On the tester's Mac the briefing was silent but for its last words.
VoiceOver keeps only the last of several announcements made at once, and
the page went as its heading, its text in pieces, and the key to press.

- `ui/ui_main.c`: the briefing's heading, page and "Press Enter" are one
  line, as are a page of reading's name and its words.
- `src/accessibility/speech`: on the Mac, `ETA_Speech_SayLong` sends the
  whole text as one line rather than in pieces.

## 0009: describe the cutscenes

Audio description: what is seen in a cutscene is said when it happens,
in the quiet between the lines the people in it speak - the place, who
is there, what is shown on the briefing room's screen. The intro movie
that plays when the game starts is described too. A shot with nothing
new to see, the same faces talking, says nothing, and nothing is said
over a character speaking.

- `cgame/cg_accessibility_cutscenes.h`: the lines, written by watching
  each cutscene. In the cutscene maps (`cutscene1` to `cutscene19`) a
  line is keyed to the shot's number, counted as each camera starts: the
  game plays them in the same order every time, and uses the same camera
  again for another moment. In a mission, which a saved game may be
  loaded into part way, to the camera's own name.
  Each line has a delay into its shot, so it is said when what it
  describes is seen (a man coming in, not before he does), and is timed
  against the cutscene's dialogue, which the scripts play the same every
  time, to end before the next line spoken - so most lines are short.
- `cgame/cg_consolecmds.c`: `CG_StartCamera` tells the module each shot
  as it starts (`CG_AccessibilityCamera`), which queues its lines. The
  first one said comes with "Cutscene. Escape skips it", as one line, for
  VoiceOver.
- `cgame/cg_sound.c`, `cgame/cg_event.c`: a sound script's voice line,
  or a general sound, played during a cutscene tells the module
  (`CG_AccessibilityVoice`), which reads its length from the WAV header;
  a waiting line is held until the speaking stops. Sound effects on the
  voice channel - a knock, a slide changing, thunder, a growl - do not
  hold it.
- The intro movie: `client/cl_cin.c` names the movie playing
  (`eta_cinematic`) and how long it has played
  (`CIN_AccessibilityElapsed`), and `client/cl_scrn.c` passes that to the
  ui module each frame of a full-screen movie
  (`UI_ACCESSIBILITY_CINEMATIC`, added to `ui/ui_public.h`), which says
  the description's lines in `ui/ui_accessibility_intro.h` as their times
  come, clear of the four times the movie speaks.
- For writing more: `eta_cameraShots 1` takes a picture as each shot
  starts and every two and a half seconds after, named for the map, the
  shot's number and its camera, and the console notes each camera.

## 0010: get around

The ET: Legacy mode's getting around, by way of its No Quarter port
(`integration/noquarter/0007`), in three new files in `SP/code/cgame/`,
built only with `FEATURE_ACCESSIBILITY`.

- `cg_accessibility_world.c`: which way the player faces, as it changes;
  what is in the way when they walk into it, and a thud or knock as they
  bump into it; steps, stairs, drops and how far a fall would hurt, and
  water and its depth; the kind of place (`navigation/place_classifier`)
  and the ways opening and closing to the sides; furniture named as the
  player comes up to it, from the map file (`map/bsp_props`); enemies in
  sight, where and how far, and friends close by; a tick while the
  crosshair is on an enemy; and the sounds that stay where things are -
  on each door, each ladder (`map/bsp_ladders`), and the health,
  ammunition, weapons and treasure lying close by. F3 says what is
  around: indoors or out, enemies in sight, the ways out, and the things
  close by.
- `cg_accessibility_keys.c`: a tap of a turn key turns to the next
  compass point and says it; held, the key turns as the game's own does.

Where the campaign differs from Enemy Territory:

- **Doors.** The campaign's server works out a cursor hint only for what
  the player looks at, and stamps no door on its entity, so the doors
  are read from the map's own entity list (`func_door`,
  `func_door_rotating`): a door's brush model is the number after the
  `*` in its "model" key. One set locked in the map (`key -1`) has the
  locked creak; one a script unlocks later is not known to be locked
  until the crosshair says so.
- **People.** Every character is the AI's: friend or enemy by the side
  the game gave it (`teamNum`, AITEAM_*; the player is with the Allies),
  named by its kind (`aiChar`): Soldier, Elite guard, Zombie, Loper,
  Partisan and so on. Friends are "Friend", not "Teammate"
  (`ETA_HudNarrator_SetFriendWords`). A fallen friend is not said: there
  is no medic to wait for.
- **Sounds.** RTCW keeps one looping sound to an entity number. The
  marking sounds take numbers of their own for the frame, counting down
  from just under the world's, where the maps never reach. A one-off
  sound has no volume of its own, so the bump is at full volume.
- **No place names.** The campaign's maps name no places and have no
  command map, so where the player is is the kind of place, and whether
  it is open sky.
- Things that are Enemy Territory's alone - flags, construction and
  dynamite sites, mines, disguises, cabinets, the command map - are left
  out of the copy.

`cg_accessibility.c` gains the settings (`eta_facingCallouts`,
`eta_doorCues` and the rest, and their volumes) and the looping sounds,
which `release/make-cue-sounds.py` makes into the download's
`main/sp_zaccessibility.pk3`: named `sp_` so the campaign's file system,
which loads only its own kinds of name, takes it, and after the game's
own. The world is read on the map's first frame, and nothing is said in
its first second and a half, which a cutscene may be about to take.

The menus offer a second generation of keys: F3, O, and the Left and Right
arrows - only where they are still bound to the game's own `+left` and
`+right`, which they keep doing while held.

- `cg_accessibility_route.c`, from the No Quarter port's
  `cg_accessibility_map.c`: the marker and the way to it round the walls
  (`navigation/navigation_system`'s path finder over half-metre squares,
  up the map's ladders), heard as a ping to turn toward - its sound by
  where it lies, ahead, to a side or behind - and the stairs, jumps and
  low places on the way said as they come. Without the command map there
  are no squares to put it on: **O** (`accessibilityWayOut`) puts it on
  the level's way out, the player's own `ai_trigger` aimed at `endmap`,
  read from the map's entity list, and says how far and which way;
  pressed again on the way, which way to turn. A map that ends by what
  happens in it, not by walking out, says so.

## 0011: turn to things, climb, and lock on

The rest of the No Quarter port's keys (`integration/noquarter/0007`),
in `cg_accessibility_keys.c`, and the lists they work from, in
`cg_accessibility_world.c`:

- **The use key** (`+accessibilityActivate`): with something under the
  crosshair the game offers to use, it is used; with nothing, the
  nearest thing to use within fifteen metres is turned to and said -
  name, direction, distance, "1 of 3" - and used on arrival when in
  reach. Further off, the view is kept on it while the player walks, and
  "in reach, F to use" said there; a thing on the ground the game picks
  up by itself as the player steps on it is let go quietly. Pressed
  again within four seconds, the next one along. At a ladder it climbs
  it, up or down, pressing the walk and look keys for the player under
  key numbers no keyboard has, and says the top or the bottom.
- **What there is to use** (`CG_AccessibilityUseTargets`): doors, from
  the map's own list as before (a locked one is said and never pressed
  at); buttons, which the server sends as movers like any door, known
  from the map's `func_button`s; the switches and levers a map hides in
  a `func_invisible_user` the server never sends, from the map's list
  too, named by their `cursorhint` or by what they work; mounted guns;
  things on the ground; the map's ladders; and flights of stairs.
- **The enemy lock** (`+accessibilityAimLock`, held): the nearest enemy
  in sight is said and followed by the turn and look keys; the next is
  taken when one falls. In Enemy Territory it ran only in a game the
  player hosted, being aim assistance against other people; the campaign
  has only the game's own soldiers, so here it always may. It also locks
  on by itself to an enemy coming into sight within forty metres
  (`eta_autoLock`, on by default), silently, and lets go for two seconds
  after a turn by hand. A cutscene stands both down.
- `accessibilityUseNext` and `accessibilityUsePrev` step through the
  list without turning, for F to take the one chosen; they are not bound
  by default, since the game's own `[` and `]` change weapons.

The menus offer a third generation of keys: F and Enter, only where
they are still bound to the game's own `+activate`, and Insert, free in
the stock config.

## 0012: lead the way

A tester, in the first mission's dungeon, heard the walls and openings
and still could not get out: they got lost between the walls. So the
way the marker's ping already follows can now lead them.

- **The walk guide** (`cg_accessibility_keys.c`, `eta_walkGuide`): with a
  marker set - O puts it on the way out - and the walk key held, the
  view is turned along the way by the same turn keys the use key and the
  enemy lock press, to the point the ping is on
  (`CG_AccessibilityMarkerSteerPoint`). Only while walking forward; a
  turn by hand takes the view back for two seconds, and the lock, F and a
  climb come first.
- **Doors on the way** are opened with use as they are reached
  (`CG_AccessibilityDoorAhead`, a door the server sends or one the map
  opens through an invisible trigger). A door opened from elsewhere - a
  button on the wall beside a gate - is gone round by: the map's list
  says which button or trigger opens which door (`eta_doorOpener`, read
  in `ETA_ReadMapEntities`), the player is taken to it, and it is
  pressed as F would. A switch that cannot be come any nearer - the
  dungeon has one behind its own door - makes that door no way through.
- **Stuck**: walking and getting nowhere, the spot just ahead is kept
  clear of from then on (`CG_AccessibilityMarkerBlocked`, until the map
  changes) and the way looked for round it - the search lets a low
  stone block through that the player cannot get past.
- Also: a person in the way is no longer said by the obstacle callout,
  which took turns with the callouts for people, and a character met
  head-on is named by what they are and which side - the client's team
  field, which Enemy Territory's players have, is the same for every
  character in the campaign, and called a guard a teammate.

## 0013: choose, and shoot back

The tester, who plays 1428: Shadows over Silesia, asked for things to
use and enemies to work the same way there: a key to step through what
there is, and a key to snap to the one chosen. And in gunfights they
were dying while still turning to find who was shooting.

- **Things to use**: `accessibilityUseNext` and `accessibilityUsePrev`,
  already there, are bound to K and J; F turns to the one chosen.
- **Enemies** (`accessibilityEnemyNext`, `accessibilityEnemyPrev`, on I
  and U): every enemy in clear sight all round, nearest first, each said
  with where and how far, without turning; the lock (Insert) takes the
  one chosen. The lock asked for by a key now takes an enemy anywhere
  round, not only in view - a blind player has no glance over the
  shoulder - while the lock by itself keeps to the view.
- **Shot**: a hit says who by and where from, from the game's own
  `PERS_ATTACKER`, and with the lock by itself on the aim is turned onto
  them wherever they are, if they can be seen. A lock the player holds on
  someone else is left alone.
- **Faster**: the keys' quick turn goes at eight times the game's turn
  speed, not five - a half turn in about a sixth of a second.
- A character is named by what they are in the lock and the list -
  "Soldier", "Elite guard" - and two of the same are never one entry.

The menus offer a fourth generation of keys: I, J, K and U, free in the
stock config.

## 0014: keep the guide on the way

The tester, led by the walk guide, found it walking them round by
itself and getting stuck - as lost as before. Traced in the first
mission, the time went in three places, each fixed:

- **A spiral stair.** The point of the way the player was taken to be
  at was the nearest in a straight line - on the next turn of the stair,
  straight overhead - and the point steered to was one the straight line
  reached only up the stairwell. The nearest point now counts a floor
  above or below as far as it would be to walk, and a point ahead is
  steered to only if the straight line is not much shorter than the way
  there (`ETA_RouteFollow`). The stair took over a minute; it takes
  seconds.
- **Jumps, low places and ladders** were said - "Jump up, press space",
  "Ladder up, F climbs" - and left to the player, who was being led and
  did not press them. The guide now presses jump at the edge of a jump
  (`CG_AccessibilityMarkerJumpNow`), holds crouch while the way goes
  under something low (`CG_AccessibilityMarkerCrouchNow`), and climbs a
  ladder the way goes up or down when the player is at it
  (`CG_AccessibilityMarkerLadderNext`, the use key's own climb).
- **Stuck.** Held against something, a jump is tried before the spot is
  kept clear of; and rocking back and forth against a wall, which moved
  the player just enough to never look stuck, now counts as stuck after
  three seconds in one spot. Standing on the way's next point no longer
  lets the guide go quiet without checking.

## 0015: the way told, the walking yours

Led by the walk guide, the tester asked not to have their autonomy
taken away entirely. So the guide's steering is off unless asked for
(`eta_autoSteer`, a new name, so an archived `eta_walkGuide 1` does not
keep it on), and the way is told instead while the player walks it
(`ETA_WayCueFrame`):

- a turn of the way is said as it comes - "Way goes left", "right",
  "back" - once it has held a moment, and not again until it changes;
- held still while walking, what the way needs there is said with its
  key - a door to open with F, a jump, a ladder, a low place - or, facing
  the way and held against something, it is kept clear of and the way
  found round it (`CG_AccessibilityMarkerBlocked`);
- a door that opens from a switch elsewhere says so and chooses the
  switch for F; one whose switch cannot be seen from this side - behind
  the door itself - is no way through from here.

O, pressed again, turns the player to face the way once
(`CG_AccessibilityFaceTheWay`) and says how far is left, in place of the
long "which way to turn" it said before.

## 0016: waypoints, and the way faced only once it is known

- O pressed straight after the way out was set turned the tester to face
  the exit through the walls - the way round them was still being
  searched for, and until it is found the ping points straight at the
  marker - and W took them the wrong way. Now O waits for the way
  (`CG_AccessibilityMarkerWayKnown`), says "Finding the way. A moment",
  and turns them as soon as it is found.
- Waypoints, as 1428: Shadows over Silesia has them: P
  (`accessibilityWaypointPlace`) marks where the player stands, up to
  nine; L (`accessibilityWaypointNext`) steps through the way out and the
  waypoints, each said with how far and where, and puts the marker on
  the one chosen, so the ping, the way told while walking and O all lead
  there. A new map starts with none. The menus offer a fifth generation
  of keys: P and L, free in the stock config.

## 0017: update from the menus, on the Mac

Every test build downloaded with a browser is quarantined, and the
tester had to find Open Anyway in System Settings for each one. A build
the game downloads itself is not. So a few seconds into the menus the ui
reads `rtcw-update.txt` from the downloads page's `rtcw-updates`
release, which the test build workflow writes - the newest build's
number, its Mac download, the download's SHA-256 and size - and, for a
build with a higher number than its own (`ETA_RELEASE_VERSION`, baked in
by the workflow; a build made by hand is "dev" and never checks), says
"Test build N is ready. F12 installs it". F12 downloads it beside the
game files, checks the size and the checksum, and hands it to a helper
(`ETA_MacUpdate_ScheduleAppReplace`, in the library's
`platform/macos/macos_update.m`) that waits for the game to close,
unzips it with ditto, puts the new app in place of the running one -
keeping the old one until the new one is in - copies the download's
sounds pk3 and guide beside it, and opens it. An app the Mac is running
from a translocated copy, never moved out of where it was unzipped,
cannot be replaced there, and the player is told to move it first.

Mac only for now: on Windows nothing asks before a new build runs.

## 0018: breakables, the facing key, and the stair keeper

- **Breakables on the use list.** The map's `func_explosive` entities
  with health (the game's default is 100) are read from the entity list
  by brush model, named by their `type` - "Breakable wood", "Breakable
  glass" - or by spawnflag 32 or 64, "Breakable, needs explosives",
  "Breakable, needs dynamite". The server sends them as `ET_EXPLOSIVE`,
  and while one is still there it is on the F, K and J list. F turns to
  it, aimed at its middle, to shoot or knife; it is never pressed at, as
  a locked door is not.
- **H says which way you face.** The compass point, the view tipped up
  or down, stairs going up or down, and what the crosshair is on with
  how far. A sixth generation of keys offers H, free in the stock config.
- **The stair keeper.** A turning stair a sighted player follows with
  the mouse; the tester, with W alone, walked into the outer wall at
  every turn. On stairs - the player rose or fell 14 units or more in
  the last 0.7 seconds, walking - with W down and no strafing, the way
  ahead is tried as the game would walk it: up to eight 16-unit strides,
  each stepping up a riser and down onto the next, with an edge where no
  floor is within 40 units below. Straight on going on up (or down), it
  does nothing; straight into a wall or off an edge, the view is turned
  the least way, up to 110 degrees either side, that keeps on the
  steps - the way the flight last bent first - and "Stairs bend left" is
  said at the bend. More than 0.6 seconds since the last step, only a way
  toward more steps counts, so it lets go on the flat floor at the top
  and the foot. Never while the arrows turn, another key has the turn
  keys, or the walk guide steers. `eta_stairKeeper 0` turns it off.
  Traced on the dungeon's square tower stair in the first mission: with
  it, W alone climbed the whole stair in about five seconds, turning at
  each corner, and came back down; without it, the player stopped at the
  first wall.

## 0019: keep what was chosen

The tester chose a thing with K, pressed F, and was turned to something
else close by. Two causes. F found the choice by looking it up on the use
list, which holds only things in sight from where the player stands now;
walked a little, round a door frame, the chosen thing was off the list,
and F went on to the nearest one instead. Now F never goes on: a chosen
entity the game still has, or a chosen switch or ladder, within about 25
metres, is turned to where it is - "Door, out of sight from here" - and
stays chosen; otherwise F says it is no longer close by, and that K
chooses again. And the way told while walking chose a door's switch for
F when the player was held at the door, over the player's own choice;
a choice made with K or J is now never taken over, and the switch is only
said. A breakable or a locked door, never pressed at, now stays chosen
after F too, so a second F stays on it.

## 0020: things and enemies apart

Patch 0019 did not cure it: the tester chose with K, pressed F, and was
still taken off what they chose. Things and enemies shared one aim, and
the lock that takes an enemy in sight by itself took it as soon as F's
turn was done, as did being shot. Now, while a thing chosen with K or J
is held, while F keeps the player facing a thing being walked to, and
for six seconds after F turns to one (`ETA_ItemFocused`), the lock does
not take the aim by itself, and being shot is said - "Hit by Soldier.
Insert turns to them" - without turning. Insert still locks on at once.

## 0021: U locks on

The tester plays on a laptop, which has no Insert, and asked for the
enemies to have a key of their own the way F is for things. U now locks
on - to the enemy chosen with I or Y, or else the nearest in sight - and
the lock stays without holding the key, onto the next when one falls,
until U again ("Lock off"), a turn with the arrows, or no enemy left in
sight ("Lock lost"). Stepping back through the enemies moves from U to
Y, free in the stock config. A seventh generation of keys offers both;
U is taken over only where it is still on the enemy step it had. Insert,
held, still locks while held.

## 0022: F, the nearest only

The tester asked that F be the nearest thing only, the ones further off
being K's and J's. F pressed again within four seconds went on to the
next one along, which took them off the thing they were on; now it is
the nearest every time, and said without "1 of 3". And F was heard
naming enemies: an enemy further than ten metres was said only once in
view, so turning the player - with F, or the lock - brought them into
view and their names with them. Enemies in sight are now said whichever
way the player faces; I, Y and U are the enemy keys.

## 0023: M switches the enemy callouts

The tester asked to be spared the console, and the mode has no page in
the game's menus. M switches `eta_playerCallouts` off and on, said either
way and archived. An eighth generation of keys offers it; M is free in
the stock config.

## 0024: O says which way, and never turns

O pressed again turned the player onto the way, and turned the tester
into a wall. The Enemy Territory mode never turns the player toward the
marker, nor does 1428: a ping leads, and the player turns. Now O again
says it in the Enemy Territory mode's words, through the same
`CG_AccessibilityMarkerWhere` - how far, "Turn left toward the marker",
"The way goes east", "Marker lies north, you are facing north" - waiting
for the way round the walls first, as before, and turns nothing.

## 0025: a quieter ping, and Backspace takes the marker away

The tester asked to rethink getting around: the ping gave them a
headache, and the Enemy Territory mode let them take the marker away
(Keypad star), which RTCW could not. Backspace now takes it away -
`CG_AccessibilityMarkerClear`, "Marker removed" - offered as a ninth
generation of keys, since a laptop has no keypad. And the ping is quiet
while the player walks the way: when the sound that would play is the
one for ahead and the player is moving, it is not played; it sounds
when the way is off to a side or behind, and when they stand still.

## 0026: turned to an opening, and waypoints with names

The tester explained 1428's N: it turns the player toward the waypoint,
and always to an opening, never into a wall. So O again turns the player
toward the way once more, but the way's direction is first tried as the
game would walk it (`ETA_OpeningToward`, the stair keeper's probe):
where a wall or an edge is in the way within about three metres, the
nearest yaw either side that is open, up to a quarter turn, is faced
instead - "Facing the opening nearest the way". With nothing open, it
only says.

And waypoints have names. P names one by the thing to use within three
metres - "Waypoint 2 set, by the button". A locked door F turns the
player to, or one the way finds opens only from the other side, is kept
as a waypoint by itself, once, on the floor in front of it - "Waypoint
3: locked door. L finds it again" - for the tester's case: the switch
found far off, and the door no longer remembered. L says each with its
name.

## 0027: F for what is close, and the facing said less

The tester asked again that F be for what is close and K and J for the
rest, up to fifteen metres. F alone now turns only to a thing within four
metres (`ETA_F_CLOSE_METERS`); further off it says "Nothing close. K
finds things further off" and presses use, as the plain key would. A
thing chosen with K or J is still turned to at any distance.

And the narrator said too much about facing. The facing callouts, said
by themselves as the view turns, are off by default - changed once for
an existing config through `eta_settingsVersion`, so a player who turns
them back on keeps them. A tap on an arrow still says the point it
lands on, now whatever that setting, and H says it on asking.

## 0028: U put back on the lock

The tester pressed U to be turned to an enemy and heard only where the
enemy was. U had kept the step back through the enemies it was given
first, in a config where the seventh generation of keys did not move it.
Now, at every start, wherever U is still on `accessibilityEnemyPrev` it
is put on `accessibilityEnemyLock`, and the step goes to Y where Y is
free. And stepping through the enemies with I or Y says what turns to
them - "Soldier, 1 of 2, behind left, 12 meters. U turns to them" - so
choosing is not taken for being turned.

## 0029: the Steam and GOG menus, and O said short

The tester heard menus that were not the game's. Their sp_pak4.pk3 is the
Steam and GOG releases' (2016): its menus carry `scralign` - how that
release's own engine stretches a piece across a wide screen - which this
UI did not know, an error at each, and a video mode list of 36, more than
`MAX_MULTI_CVARS` (32), so the system menus failed to load. `scralign`
and its word are now read and set aside (this engine scales the whole
640 by 480 menu), and the limit is 64. Checked with the tester's own
game files: the menus load without an error.

And after O turns the player toward the way, only where it leads is
said - "Facing the way. The way out, 143 meters, 24 meters above you" -
not the marker's whole report.

## 0030: one use, waypoints chosen before they are gone to

The tester opened a door with its button and heard it lock again, each
time a key went near F. G is the game's kick, beside F, and a kick works
a button as use does; a switch with no entity of its own also stayed
chosen after use, and the next F pressed it again. Now a chosen thing is
let go once used, whatever it is; F pressed again within fifteen seconds
and a couple of metres of what it just used says "Just used. F twice
quickly uses it again" and presses nothing, unless pressed twice
quickly or the player has chosen something with K or J; and a tenth
generation of keys lets go of G where it is still on `+kick` (X still
kicks).

And waypoints are chosen before they are gone to. L stepping through
them started the marker and its ping at each; now L only says each -
"Waypoint 1, by the luger, 5 meters, ahead. O leads there" - and O sets
the marker on the one chosen. A waypoint is named for the thing to use
nearest it within six metres ("by the stairs up"), else a thing the map
names in the room within four, else the kind of place when it is more
than "indoors".

## 0031: the button chosen again with K, and G kicks again

The tester's report was of J and K, not G: the button they had just
pressed was still the nearest thing, so K or J chose it next, and F -
which let a thing chosen with K or J through - pressed it again. Now the
one F has just used (its entity, or where it is within 48 units) is held
back even when chosen, and K and J say "just used" of it. Checked at the
first mission's cell switch with the tester's own game files. The kick
goes back onto G (an eleventh generation of keys, where G is empty).

## 0032: getting closer, and where the player has been

The tester asked how to know they were going the right way, and not
round in circles. Two things answer it. With a marker, every twelve
seconds of walking (six metres or more) how far is left is compared
with before - along the way round the walls once it is known, as the
crow flies until then, and never one against the other - and said:
"Getting closer", "Getting further", "Not getting closer". And a trail
is kept, a point every two seconds a metre or more on from the last,
twenty minutes of it: walking back onto a point a minute old or more is
said with how long ago, "You were here 3 minutes ago", not again for
half a minute nor until the player has walked fifteen metres; coming
back to a waypoint is said by its name, "Back at waypoint 1, by the
luger". Checked in the first mission with the tester's own game files.

## 0033: the lock lets go, and things heard where they are

Three from the tester. The lock pressed on with U stayed on a dead enemy
- or went on to the next - until U again; now an enemy fallen under the
lock ends it: "Down. Lock off" (a lock taken by itself ends silently).
Checked on a soldier in the first mission.

And two sounds, from the games the tester plays. As 1428 sounds its
chosen point, the thing chosen with K or J plays `chosen_beacon.wav` - a
soft two-note beep, quicker and gentler than the marker's ping - from
where it is, out of sight too, until the player is in reach, uses it, or
chooses another. As BROK the InvestiGator plays its fights, each enemy
in clear sight within 25 metres, all round, plays `enemy_presence.wav` -
a low double pulse, unlike the crosshair's bright tick - from where they
stand, at half the crosshair cues' volume; looked for ten times a
second, six at most. `eta_enemyCues` turns it off, and M switches it
with the enemy callouts. Both sounds are made by
`release/make-cue-sounds.py` with the rest.

## 0034: one beep for a choice, and what each thing is for

1428 had no beep all the way to a chosen point, the tester said; 0033's
was. The thing chosen with K or J now beeps once, from where it is, as
it is chosen. And, from BROK the InvestiGator, where each thing in a
scene says what it is for: the map's links, read for the door openers,
are kept the other way round too (`eta_opensDoor`, a switch's or a
button's brush model to the door it works), so a button or switch on the
list is named with its door and where that door is - "Button for a door
ahead right 4 meters" - and a door worked from a switch elsewhere is
"Door that opens with a switch". Checked at the first mission's cell
switch. Waypoints named for such a thing keep only "button".

## 0035: waypoints onward or back

The tester went round in circles, not knowing which waypoint led on
through the level and which led back. L now says of each waypoint
whether it is "on the way out" - nearer the level's way out than the
player is, by more than five metres - or "back the way you came",
measuring as the crow flies with height counted double, since the way
out is often a floor or two up. Checked in the first mission: a waypoint
by the start said "back the way you came", one on the tower stair "on
the way out".

## 0036: ways on

The tester kept getting lost: the waypoints, the marker and the things
on the list each said where something was, and none said where it led.
A sighted player entering a room sees its ways out at once, and which
one they came in by. F3 now says that. From where the player stands the
floor is spread over in 32-unit squares, each step asked of the game's
collision as the walk guide's search does, as far as a walk of 14
metres. Where the spread is still going at that distance there is a way
on, and the squares it reached there side by side are one way - cut in
quarters when they spread wide, so open ground is not one way all round,
and joined again when their walks pass the same place half way, so a
corridor into a room is one. A door the spread reaches is a way too, even
into a dead end. Each way is named by what its walk goes through first:
a door (locked, or opened by a switch elsewhere), a rise of 40 units
(stairs, or a slope when no square rises a step on the last), walls
closer than 112 units each side (a doorway, or a corridor when it runs
128 units or more), or a ladder's foot or top; otherwise an open way.
Whether the player has been through a way is read off the trail of where
they walked; the one walked most recently is "where you came from".
"Toward the way out" goes on the one way whose far end is nearest the
level's way out, by more than five metres than the player is. F3 again
within ten seconds goes through them and chooses each for O. A look also
runs by itself, a few milliseconds a frame, each time the player has
walked five metres, and a new place - the trail not near it for half a
minute - with three ways on or more is said: "New place, 3 ways on".

The walk guide's step refuses a stair that rises two steps in one square
as a ledge to jump; the spread walks it in two halves, and climbs a step
it can walk back down. Squares are kept by their place on the grid, not
by where the step landed after being nudged to fit, which had a stair
come back on itself. Checked in the first mission - "Door that opens with
a switch ahead right, 3 meters" by the cell switch, "Stairs up ahead, 1
meter" at the tower's foot, "Stairs down behind, where you came from"
after walking up - and in the village: the cellar's stairs up, and a
double door said once, from both sides.

## 0037: the Accessibility menu

The tester asked for the settings to be in a menu, as the ET mode keeps
them under ACCESSIBILITY, rather than on keys or in the console. The
pages are the mode's own file, release/rtcw/ui/accessibility.menu, in
its pk3 with its sounds: a first page and four more - what you are told,
sounds, volumes, and moving and aiming - each a column of yes or no
rows, the volumes a choice of full, 75, 50, 25 percent or off. The
button that opens them goes into the game's own menus as they load
(UI_AccessibilityMenus), from release/rtcw/ui/accessibility_tabs.menu:
after OPTIONS in the main menu and after SYSTEM among the paused game's
tabs. The game's menu files are the game's and are not shipped, so the
button is one item parsed into the loaded menu and moved after the item
it follows, where the arrows come to it. Not among the Setup tabs OPTIONS
opens: that screen gives the keyboard to its Controls page at once, and
its tabs are out of the arrows' reach. The two names in each tab line
are bare: the menu reader joins quoted strings side by side into one,
which first made "main" "options" into "mainoptions".

The settings and their defaults are in one list,
cg_accessibility_settings.h, which the cgame registers from as before
and the ui now registers from too, so the pages show the right value
before any mission has loaded the cgame. The cgame now re-reads them
every frame - before, a setting changed during a mission took effect at
the next one. Escape on an Accessibility page goes back a page, and from
the first page to the menu it came from, rather than out of the paused
game's menus altogether as the game's own pages do. Checked from the
main menu and from the paused first mission: each page said on opening,
each row said with its value, a change said and kept in the config.

## 0038: readable menus and HUD

A sweep for what is on screen and never said.

In the menus: the Controls page took every key on a binding row, so the
arrows were stuck on its first row, and Escape too; a row now takes only
Enter (and the next key while it listens), and passes the rest to the
menu. Each binding is said in words - "Page Down", not the "PGDN" the
screen shows and a screen reader spells - and labels lose the colon and
spaces the screen puts before the value. A list - the saved games, the
mods - took Up and Down at its ends, so the buttons under it could not be
reached: Down from the last row and Up from the first now go on to the
next control. A button the game draws twice, the copy lit for the
pointer (BACK and back_alt), was said twice for one press; the same
words on the same screen within a quarter of a second are said once.
Escape on a page of the main menu's Options goes back to its tabs, which
the keyboard could not otherwise reach. The load screen's autosaves
switch, whose choices have no words, says yes or no, and the books' page
corners say what they are.

In a mission: the exit's mission figures (time, objectives, secret areas,
treasure, attempts, from CS_MISSIONSTATS) are said with "Exit", and again
with "Mission complete" when g_reloading says the next map is coming;
secret areas and treasure are counted as each is found; the item made
ready with the item keys, the stamina bar run out, a gun's heat bar near
the top, the weapon in hand out of ammo, and the dynamite's timer as it
is set, are said. The game keeps no air bar, but drowns a player twelve
seconds under water (g_active.c); with the head under, "Air running out"
is said at seven seconds and "Drowning" at twelve.

Checked: Controls walked from end to end and its Move tab; the Load
screen through to its buttons and back; Options' tabs, System and Game
options read; "Out of breath" after sprinting; the stats string parsed
as the game writes it.

## 0039: skill levels and headings

The new game's skill levels are said with what each is - easy, medium,
hard - after the game's jokes for them, by the items' names in
play_menu. A button with nothing to do - no action, no cvar, no focus
script, such as the Save screen's title "Save", said just before the
Save button - is passed over by the arrows. Checked: a game saved from
the paused first mission by the keyboard alone, "Game Saved" said.

## 0040: Escape back to the pause menu

In the paused game, Escape on one of its pages - Save, Load, Controls,
Options, System, Leave - closed every menu and put the player back in
the fight. It now closes the page and returns to the paused game's
menu, on the tab the page was opened from; Escape there resumes the
game, as before. Checked from the first mission: Controls and Options,
each left with Escape, the next Down landing on the tab after.

## 0041: the ways on with L

The tester asked why a way on needed F3 to choose, when L already went
through the places to go and they have names. L now goes through one
list: the ways on from where the player stands, nearest first, said as
F3 says them, then the way out, then the waypoints; semicolon, the key
beside L and free in the stock config, goes back through it (bind
generation 12). Choosing a way sets where O leads, as a waypoint does.
The list stays as it is while the player stands still, however long
the choosing takes, and starts again from its first way once they have
walked somewhere else (the look the ways come from, CG_AccessibilityWaysList,
is made again when the player is two metres from where it was made). F3
still says all the ways, and now ends "L and semicolon go through them";
F3 pressed again no longer picks. Checked in the first mission: L
through three ways on, the way out and a waypoint just set, semicolon
back, O leading to the door chosen.

## 0042: the ways numbered by kind

In 1428 the tester had what there was to find numbered, and asked to
know here how many doors there are. F3 now begins with the count of
each kind - "3 ways on: 2 doors, 1 doorway" - and so does the new-place
callout; each way of a kind there is more than one of is numbered,
nearest first - "Door 1 of 2, behind, 8 meters, new" - in F3's list and
as L and semicolon go through them. Checked in the first mission by the
soldier's corridor: two doors and a doorway, so said.

## 0043: explore with V

The tester asked how to move freely without getting lost, and chose two
things: a key that goes where they have not been, and how far they have
got. Every way on a look finds - F3's, L's, and the look taken as the
player walks - is now kept for the whole level, one entry for each way
however many looks see it (within 128 units of where it starts or where
it leads), and is tried once the player has been within 72 units of
either; a way the trail had already been through when it was found is
tried from the start. V leads to the nearest way not yet tried, wherever
it is - nearest as the crow flies, a floor counting double - by setting
the marker on it, so the ping and the walk guide take the player there
round the walls; V again within eight seconds, to the next nearest.
Reaching it is said with what is left. The progress - new ways left,
ways tried, and the level's doors gone through (within 56 units of a
door's middle) - is said with V and at the end of F1. V is free in the
stock config (bind generation 13).

Checked in the first mission: by the soldier's corridor, V named the
nearer of its two doors, V again the other; at the door, "New way
reached. 2 new ways left", and V then led to the next.

## 0044: the things left, and back after a fight

The tester wanted every item and everything there was to use, and lost
track of them: a fight took them away from a room, and nothing
remembered what was left in it. Everything K and J have on their list -
things on the ground, buttons and switches, things to break, not doors
(V's ways), ladders or stairs - is now looked at twice a second and kept
for the whole level (cg_accessibility_things.c). An item or a breakable
is done when its place is in plain view within 15 metres and the server
no longer sends it; a switch, when F presses it. T leads to the nearest
thing left by the marker's ping, T again within eight seconds to the
next; one within four metres is said with what to do with it instead
of a ping. The things left are said with T, on reaching one done, and
at the end of F1. T is free in the stock config (bind generation 14).

A fight begins when an enemy comes into sight after ten seconds with
none, and is over when none has been in sight for six; if the player
ends it more than four metres from where it began, "Fight over. O leads
back to where it began", and that place is chosen for O, as L chooses.

Checked in the first mission: T named the Luger at the start, "Walk
onto it"; walking onto it, "Done. Nothing else found to take or use".
By the cell switch, T listed the switch, a breakable and an item left.

## 0045: the things from the map

The tester nearly finished the first level, and could not find the
lever at its end after a fight: T knew only what had been on K and J's
list, within 15 metres and in sight, and the fight had kept them from
ever coming near it. The map's own list of what it holds now goes into
T's as the level starts (CG_AccessibilityMapThing): every item it places,
by its origin and the game's name for it, every switch or lever in an
invisible trigger that is not a door's own handle, and every button,
one entry where several share a place. A seeded item takes the entity
number of the item K and J later see there; until then it is done when
its place is in plain view within 15 metres with no item on it. The
first mission's list: 29 items and 7 switches. Checked: from the start,
T names the Luger, then switches across the level; from near the end,
"Switch, ahead, 12 meters" - the lever.


## 0046: O leads on, numbered places, and no way through a locked door

The tester was still getting lost near the end of the first level: the
guidance led them wrong, they could not tell where they were, and there
were too many keys. Played there with only what is said, as they play -
the walk guide off, O, W and F - a test player went round and round
between three rooms. Four causes, each fixed:

- Every key that leads somewhere shared O. Pressed after T or V, O
  turned the player to the thing they had chosen, not on. Now O is the
  way on: the way out, unless a place was chosen with L in the last 20
  seconds; a marker T, V or anything else set is replaced by the way
  out, and O again faces the way only on O's own marker. A fight over
  keeps where it began as a waypoint for L, instead of taking O.
- A door the map locks for good ("key" -1, which only the soldiers' own
  door triggers open) was no wall to the way, which uses the map's
  collision alone: from one side the way went through it, from the door
  itself round, and back again through. Closed locked doors are now
  walls to the way (ETA_RouteThroughLocked); one standing open, as a
  soldier left it, is not.
- Standing on the step before a door, the search's first square could
  take no step, and O said "No way found from here yet" for good. The
  search now starts where the player stands or a little off it, wherever
  a first step can be taken (ETA_RouteStartAt).
- O said how far the way out was, not where to turn, and the player
  walked past the corner. O now says the next turn - "Facing the way. 6
  meters, then left. The way out, 35 meters" (CG_AccessibilityMarkerTurn)
  - and walking up to it, "Left", a couple of metres before it. A
  closed door just ahead along the way is faced: "Facing the way. A
  door: F opens it".

Places are now numbered as they are come to - a look for the ways on
that finds three or more, or a switch - and named by a switch in them,
else a thing lying there, else their ways: "New place 4, by the switch.
3 ways on: 2 doors, 1 doorway", and coming back, "Back in place 4, by the
switch". F1 says which place the player is in. And the crosshair word is
deduplicated by the word: a door and its handle are two hints, both
"Door", and walking through doors said it eight times over.

Checked: a test player that only follows the speech - O at a turn word
or a wall, F at "F opens it", W in steps - reached the exit from the
rooms where the tester was lost in 49 seconds. Before, walking there
with O and W alone went round the same three rooms until the test ended.

## 0047: T turns you toward its thing; treasure and secret areas

The tester followed T's ping as they follow O's, pressed O to be turned
toward it - and, O now leading on, were turned to the way out. T now
turns the player toward the way to the thing it chose, as O does to the
way out (CG_AccessibilityFaceTheWay), with the next turn said; T again
within eight seconds of the last press chooses the next nearest, and T
later, while that thing is still the marker's and not done, turns the
player toward it again. V, the same for the way it chose.

Treasure is now its own kind on T's list: counted - "1 treasure, 2
items" - and named "Treasure" (the game's own name for it is "Treasure
Item"). The level's secret areas are read from the map: a trigger of the
player's own aimed at a "secretN" of the script, at its brush's middle;
or a script trigger aimed at one, at whatever fires it - a wall to break
("Secret area, through something to break"), or nothing of its own,
where it stands. One fired by picking up a treasure is that treasure, on
the list already. One just behind a door a switch opens says so: near
the end of the first level, the wall its lever lowers. A secret area is
found when the mission's figures count one more while the player is
within twelve metres of it. Within ten metres of one not found, "A
secret area is near, 8 meters, left" is said, once.

eta_secretsLead, in the Accessibility menu's Moving and aiming page as
"T leads straight to secret areas", is on by default; off, T leaves the
secret areas out of what it leads to and only the hint is said. A secret
area never names a place.

Checked in the first mission: from the room with the end lever, T lists
"5 treasure, 24 items, 7 switches, 4 secret areas", the secret behind
the lever's wall as "Secret area, behind a door a switch opens", and is
said near as the room is come to; with the setting off, T goes from the
switch to the button, past the secret.

## 0048: down the round stair, and stopped at the edge

The tester, going down a turning stair, still fell. The round stair by
the radio room in the first level showed why: walked straight, a round
stair carries the player out to its outer wall; the stair keeper turned
them only once the way ahead was shut, so they slid down along that
wall, and halfway down the gap between the wall and the steps caught
them - stuck in it, in the air, falling. Four changes to the keeper
(cg_accessibility_keys.c):

- The way on is tried a little slimmer than the player (6 units each
  side, not 2) and a hair above the feet: sliding along the curved wall
  the player's own box was already a fraction inside it, and every way
  tried from there began "in the wall", so the keeper never turned.
- It is tried first as a body 12 units wider each side, so the turn
  comes before the wall rather than at it, and as the player's own
  width only where the wide body fits nowhere.
- A wall close beside the player - found by a thin post at waist to
  chest height, square to each side and half way to ahead, so the treads
  stepping up beside the player on a round stair are not taken for one -
  is steered away from, up to 30 degrees, whether or not the way ahead
  is open, and nothing is said for it.
- On stairs is felt sooner: a step's worth up or down over 300 ms, not
  700; and held against a wall with W down, the steps going on to one
  side or the other count as stairs (the top landing of the round stair
  meets its wall two steps down). Held still against a wall on stairs,
  the keeper stays on.

And the edge guard (ETA_EdgeGuardFrame, eta_edgeGuard, "Stopped at the
edge of a drop" in Moving and aiming): walking forward on the ground,
the way ahead is tried as the keeper tries it, and where nothing is
underfoot within the distance the player needs to stop, and the drop
there would hurt (the drop warning's own fall-damage height) - or, on
stairs, is more than a few risers - the walk key is let go: "Edge. Drop
4 meters. W again goes over". W again there goes over. Never with jump
held, nor into water.

Checked on the round stair by the radio room, walking down from its top
with W alone, three times: before, each walk was caught against its
outer wall halfway down; now one went all the way to the floor at its
foot, and two left it by the radio room's doorway on the way. The tower
stair and the round stair walked up as before. The edge guard stopped
no walk down either stair; it has not yet been tried at a real drop.

## 0049: fewer keys

The tester, with some fifteen keys for getting around, still got lost,
and asked for fewer, merged. Getting around now takes O (go on), L
(choose where to go), T (things), F (use), U (fight) and F1 (where you
are). What the others did is folded in:

- F3's ways on are L's: the first L in a new place says how many of each
  kind there are, then the first way (CG_AccessibilityWaysSummaryText).
- V's nearest way never tried, anywhere in the level, is on L's list
  after the ways on from here and before the way out, unless it is one of
  them (CG_AccessibilityNewWayNearest): "Nearest way not yet tried: Door,
  behind left, 30 meters. O leads there".
- Semicolon's step back is L going round.
- H's facing is at the end of F1's place: "In place 3, by the switch, of
  5 found, facing west".
- K and J's things to use are T's further off and F's close by; I and
  Y's enemies are U's nearest.

The retired keys (bind generation 15) are let go of once, and only where
each is still on the mode's own command; the commands stay, for a player
who binds them. The spoken hints that named them now name L, T or F.

Checked in the first level: from the start of the room before the end,
L said "3 ways on: 1 open way, 1 locked door, 1 doorway. Open way
behind, new", then the doorway, the locked door, "Nearest way not yet
tried: Doorway, behind, 107 meters", and the way out; F1 ended its place
with "facing west"; and a config with generation 14 had F3, V, K, J, I,
Y and H let go of, and kept L, O, T and U.

## 0050: areas to explore, as in 1428

With the six keys of 0049 the tester was more lost than before: L had
the ways on, a new way, the way out and the waypoints all on one list,
and T had every thing in the level. They asked for the level to be
treated as areas to explore, as 1428: Shadows over Silesia has, with a
key set of its size - not too many, not too few.

The map compiler already cuts every map into areas, split only where a
door closes the way (an area portal). src/accessibility/map/bsp_areas.c
reads the map's planes, nodes and leaves, forward only as the ladders
are read, and finds a point's area by walking the tree down to its leaf.
cg_accessibility_areas.c finds each door's area on either side
(CG_AccessibilityDoorBox: the model's box moved to a turning door's
origin), merges the halves of a double door, and:

- says the area come into, once the player has been in it 0.7 seconds:
  "New area, area 3. 2 doors out, 1 to a new area. 4 things left here",
  or "Back in area 3. 1 thing left here". Areas are numbered as first
  come into; the first is not said over the start. The menu's "New area
  and its doors out" (eta_waysCallouts) keeps it quiet, and the numbered
  places are not said where a map has areas.
- X (bind generation 16, taken over only from +kick, which G keeps): the
  doors out of this area, nearest first, each "to a new area" or "back
  to area 2", "where the way out is" for the one into the way out's
  area, "locked" for one that will not open by hand; the marker goes
  just through it, and the player is turned toward the way, as T does.
  X again within 8 seconds and within 80 units of where it was pressed
  is the next door; X while walking toward one turns toward it again.
- T keeps to the area: "3 things left in this area", and with none,
  "Nothing left in this area. 12 things in other areas. X finds the
  doors out". A thing whose point is in a wall is looked for a little
  way off; one with no area found counts as here within 400 units.
- L is the waypoints alone; O has the way out and X the doors out.
- F1 says "In area 3, of 5 explored. 2 doors out, 1 to a new area" in
  place of the place and the ways tried, and the things left in the
  level.

Checked in the first level: 13 areas and 18 doors between them; at the
start X said "Area 1. 2 doors out, 2 to new areas. Door 1 of 2, to a
new area, ahead right, 59 meters, 10 meters above you" and turned the
player toward the way; T said "7 things left in this area: 4 items, 3
switches" of the level's 40.

## 0051: choose, then O leads, for everything

The tester, used to 1428, where keys go forward and back through the
items, as through the waypoints, and one more leads to the one chosen
while W walks, pressed T to choose and walked; T again on the way went
on to the next thing. So every list now only chooses, and O leads:

- T and Y (bind generation 17, Y only where it is still empty) go
  forward and back through the things left in the area, nearest first:
  "7 things left in this area: 4 items, 3 switches. 1 of 7, Luger,
  ahead, 4 meters. Walk onto it", "2 of 7, Switch, ahead right, 54
  meters. O leads there". The list keeps its order while it is gone
  through; it is made again in another area, or 30 seconds after the
  last press. Things done since are passed over.
- X goes round the doors out of the area the same way, and chooses the
  point just through the door.
- L and K (generation 17, K only where empty) are the waypoints, forward
  and back.
- O takes the choice, puts the marker on it and turns the player toward
  the way at once (CG_AccessibilityFaceTheWay); O again turns toward it
  again, as for the way out. The choice no longer lapses after 20
  seconds: it stands until O takes it, another is made, or Backspace
  lets go of it with the marker (CG_AccessibilityChosenClear).

Checked in the first level: T, T, T, Y said items 1, 2, 3 and 2 of 7;
O then said "Facing the way. 5 meters, then right. Switch, 54 meters, 6
meters above you"; X and X said doors 1 and 2 of 2; Backspace and O led
to the way out; Y, K and X were bound in a config from before.

## 0052: the new ways on X

The tester found it hard to find new ways to explore: with the areas,
L no longer had the ways on or the nearest way not yet tried, and X had
only the doors the map counts between areas - and an area can be a
whole floor of rooms and corridors. X's list is now what is new, nearest
first - the doors to areas not yet explored, and the ways found in this
area and never tried (CG_AccessibilityNewWayAt, from the frontier V
kept), less any at one of its doors - then the doors back to areas
explored. With nothing new in the area, the nearest way not yet tried
in another area (CG_AccessibilityNewWayNearest) comes last. A way tried
since the list was made is passed over. The first X in an area says
how many new ways there are: "Area 1. 2 doors out, 2 to new areas. 1
new way here. 1 of 3, new doorway, ahead, 4 meters. O leads there".

## 0053: what was explored, kept through a reload

The tester died or loaded a save, and X then called doors "to a new
area" that led into places they knew: the areas explored and the ways
found lived only as long as the cgame. They are now written, two
seconds after a change at most, to accessibility_explored.txt in the
home folder - the map's name, each area come into with its number, and
each way found with whether it was tried (CG_AccessibilityFrontierGet) -
and read back when the map's areas are read (CG_AccessibilityFrontierPut).
A file from another map is ignored, so coming to another level starts
fresh.

Checked in the first level: through the door from the start's area,
then the level started again: X said "2 doors out, 1 to a new area" and
"door back to area 2", and F1 "In area 1, of 2 explored".

## 0054: F turns to what T chose

The tester chose a switch with T, went there with O, and pressed F: F
turned them to the thing it had last been kept on, or to whatever was
nearest. F knew nothing of T's choice. Now:

- a new choice with T, Y, X, L or K lets go of what F was kept on
  (CG_AccessibilityUseChoiceClear);
- where O last led to a thing T or Y chose, for two minutes, F turns to
  the thing F finds within 40 units of it, within 4 meters
  (CG_AccessibilityLedTo); a door X chose is not a thing, its point
  being in the room beyond;
- and where F finds nothing there - a switch the map hides in an
  invisible trigger, which T knows from the map but F's look round does
  not - F aims at the point itself: used at once within reach, or turned
  to with "A step closer, and F uses it".

Checked in the first level, between a button and the button for a door
3.5 meters apart, with a door that opens with a switch beside them: F
on the button, then T to the button for a door and O; F had turned to
the door, and now said "Button for a door, ahead left, 3 meters. A step
closer, and F uses it"; a step on, F used it: "Done. T chooses the
next".

## 0055: F for what T chose, straight away

0054 had F turn to T's choice only once O had led there. The tester
chose with T and pressed F straight away, and F still turned to the
nearest thing. Now a thing chosen with T or Y, not yet gone to, or the
one O last led to (CG_AccessibilityThingChoice), is F's: further off
than F's 4 meters, F leads there as O does (CG_AccessibilityWayOut takes
the choice) or, once led, turns toward the way again - led again if the
marker has gone; close by, F turns to it and uses it, as in 0054. When
the thing is done, F lets go of it (CG_AccessibilityLedClear).

Checked in the first level: T to a switch 54 meters off, then F: "Facing
the way. 5 meters, then right. Switch, 54 meters"; by the buttons, T to
the button 2 meters off and F: "Button, right, 2 meters", then "Done".

## 0056: game files that are not the game's own, named

The tester heard the weapons reload, the footsteps and the main menu as
a remake has them, with the menu's theme gone: a pk3 that is not the
game's own, left in a main folder, wins over the original's sounds and
menus. Nothing in the mode ships or changes them, and the tester could
not look through the folder. Nine seconds into the menus, once, the
pk3s the game finds (trap_FS_GetFileList "" "pk3") are checked against
the campaign's own five, the multiplayer mp_ ones and the mode's
sp_zaccessibility.pk3, and any other is named, with where to move it
from (UI_AccessibilityExtraPaksFrame).

Checked with a z_realrtcw_test.pk3 put in the home main folder: "Your
game's main folder has a file that is not the original game's:
z_realrtcw_test.pk3. It can change the game's sounds, music and menus.
To have the original game, move it out of the main folder beside the
game"; without it, nothing is said.

## 0057: F never falls back to the nearest while a thing is chosen

The tester, with a thing chosen with T close by, pressed F and was
turned to the stairs beside them. Three ways F still let go of the
choice:

- the thing close by but not in sight - F's trace to a switch set in a
  wall hit the wall - fell through to the nearest thing. A trace that
  ends within 40 units of the thing now counts as in sight, and one that
  does not leads there as O does (CG_AccessibilityWayOut), never to the
  nearest;
- "Just used" stopped F straight after something else had been pressed
  nearby, though a new thing had been chosen since (ETA_UseThingChosen).

Checked in the first level: F on the button, T to the button for a
door, F: "Button for a door, ahead left, 3 meters. A step closer, and F
uses it"; a step on, F: "Done".

## 0058: a script's unknown weapon passed over, not the end of the mission

The tester heard "Problem: a character is given ..., 12 letters, which
the game cannot find" through the first level, and at its way out was
put out of the game. The level's scripts there name weapons the game
does not have: a remake's scripts, from a pk3 in a main folder whose
name sorts after pak0.pk3 and so wins over the game's own maps/*.ai.
At parse time 0006 already passed over such a giveweapon; the actions
themselves - giveweapon, takeweapon, selectweapon, suggestweapon,
givearmor and giveinventory - still ended the mission with "AI
Scripting: ... unknown weapon". Each now prints a warning, sets
eta_problem, which the cgame says, and goes on (ETA_SCRIPT_UNKNOWN).
Both reports now say the likely cause: a file in the main folder that
is not the original game's.

Checked with a copy of escape1.ai giving the player weapon_realknife,
in an x_test.pk3 in the home main folder (a zz_ name is turned into sp_
by the engine's own sort, and skipped): the mission went on, and
"Problem: a character's script uses weapon_realknife, which this game
does not have. A file in the main folder that is not the original
game's is the likely cause" was said.

## 0059: F10 moves those files aside

The tester did not know which files were the remake's. The files 0056
names are kept, and F10 in the menus moves each into a folder "not the
original game" inside the main folder it is in - the home one or the
game's own - with rename(), so it can be put back by hand. The engine
reads only the pk3s directly in main, so they are no longer loaded once
the game starts again. Only the files the game itself found are moved;
one that cannot be moved is named, to be moved by hand.

Checked with an x_test.pk3 in the home main folder: "F10 moves it into
a folder of its own"; F10: "Moved x_test.pk3 into the folder not the
original game, inside the main folder. Quit the game and open it again
to have the original game"; the file was in main/not the original game,
and the next start said nothing.

## 0060: a ledge said once, until the player moves on

"Ledge ahead, 2 metres down" came again every four seconds while the
tester stood still at it, and again whenever something in front or a
turn broke the probe off it and back. A drop is now said again only
once the player has moved 3 meters from where it was last said, or it
is a different drop (ETA_DROP_SAME_PLACE).

## 0061: the intro back at start

The tester found the intro movie no longer started. The engine plays it
at start only while com_introplayed is 0, and the options' "Reset to
defaults" (resetDefaults, from the multiplayer menus) sets it to 1 for
good. With the mode, resetDefaults no longer does; and once (bind
generation 18), a com_introplayed of 1 is put back to 0 and the intro
is played there and then, Escape still skipping it.

Checked with com_introplayed 1 and generation 17 in the config: "Intro
movie. Escape skips it. Rain falls on dark rubble" at start, and
com_introplayed 0 and generation 18 written back.

## 0062: the alarm, quieter, and its box on F and T

An alarm going gave the tester a headache and drowned out what they
navigate by, and they could not tell whether its box was anywhere on
the lists. The alarm box (ET_ALARMBOX) was on neither.

- F's list has it: "Alarm box, ringing" while it rings, which F
  presses - pressing it switches the alarm off - and "Alarm box" while
  quiet, which F only turns to (locked), so it is never set ringing.
  One destroyed (frame 2) is left out. Its middle is in the wall it is
  set in, so it is seen from 12 units out toward the player.
- T's list has a ringing one, as a switch.
- The alarm's sound - the klaxon an alarm box gives the dlights it sets
  going, played by the cgame as a one-shot each light cycle - is played
  instead as a loop at eta_alarmVolume (default 50 percent; "The game's
  alarm volume" on the Volumes page), which a one-shot cannot be; off,
  not at all; at full, as the game plays it. A loop sound named alarm,
  klaxon or siren on any entity follows the same setting.

Checked in the first level by the alarm box off the start's corridor:
F said "Alarm box, ahead, 1 meter" and did not press it.

## 0063: the builds in the campaign's own repository

The test builds move from the Enemy Territory mode's releases page to
this repository's own, which is public for it: the Mac game's updater
reads rtcw-update.txt from this repository's rtcw-updates release
(UI_UPDATE_MANIFEST_URL), and the workflow publishes there. Builds from
before the move read the file on the old page, which the workflow keeps
updating to name the newest build here; the campaign's builds are taken
off the old page.

## 0064: back to the areas explored, and the status on four keys

The tester finished the first level, but came to its last area with a
rifle still left behind, and no key went back through the areas already
explored. And F1, with everything on it, was long to wait through; they
asked for it split, as 1428 has it.

- Semicolon (bind generation 19, only where empty): the areas explored
  other than this one, those with things left first, nearest first,
  then the rest, round again (CG_AccessibilityAreasBack); each is
  chosen for O, which leads to where the player first stood in it - a
  spot kept as the area is come into, and in accessibility_explored.txt
  - or, for one without, just through a door into it.
- F1: the area, the kind of place, what is left here and in the level,
  and the objectives done.
- H: health and armor. I: the weapon, its ammo, and what is carried.
  V: the facing and what is ahead, as before, and the coordinates in
  meters from the map's middle. All generation 19, only where empty.
  Z stays the game's alternate fire.

Checked in the first level: F1, H, I and V said as above; through the
door from the start's area, semicolon said "1 other area explored, 1
with things left. 1 of 1, area 1, 9 things left, ahead, 61 meters, 24
meters below you. O leads there", and O led there.

## 0065: what unlocks a door with no switch; areas cut at every door

In the second level the tester found a door locked and no switch for it
on T's list - there is none: the door unlocks when the player reaches a
place, or opens another door, through target_locks, relays and the
level's scripts. And T's list there was most of the level, since one of
the compiler's areas is most of the castle.

- cg_accessibility_unlock.c follows each locked door's target_lock, and
  each named door no button, switch or soldier's door trigger opens,
  back through the entities that aim at one another and through the
  alertentity and trigger lines of maps/<map>.ai and .script, to what
  the player can reach: an ai_trigger for the player, a trigger_once or
  trigger_multiple, or another door. Those are on T's list as "Spot
  that unlocks a door" (done once walked onto) and "Door that, opened,
  unlocks another". The second level has 7, the first 6.
- ETA_BspAreas_SplitAtDoors cuts the areas again at every door: the
  map's leaves that touch, in the same area and clear of every closed
  door's box, are one room; a room of fewer than three leaves is none.
  The second level has 16 areas and its start room 11 things, not 18;
  the first 15 areas and its start room 3 things, not 7. The explored
  file is marked "rooms", and one from before is not read.

## 0066: doors the script opens outright, and doors locked for good

Run over the campaign's 26 playable maps, 0065 left 49 of 137 locked or
named doors unexplained. Two causes: a locked door can also be opened
outright by a relay the script sets going, not only unlocked by its
target_lock, so that is now followed too; and 12 locked doors are never
unlocked by anything - a target_lock nothing fires, or none - scenery,
now said as "Door locked for good" by F and "locked for good" by X
(CG_AccessibilityDoorNeverOpens). 28 remain, opened as the story goes on
- an AI's own script, a scene - with no place for the player to go.

## 0067: the areas are the soldiers' rooms

Cut at every door, an area of the second level was still most of the
castle - 60 meters across, several floors, eleven things - since much
of it is joined by archways and corridors with no door; and the leaves'
boxes, which overlap through walls, joined more. The tester: each area
should have its own things.

The game's bots already have the level cut into rooms: the clusters of
maps/<map>_b0.aas, which their compiler divides at every door and every
doorway or narrow opening, a portal between two clusters.
ETA_BspAreas_LoadAas reads its planes, nodes, areas, area settings and
portals (the header unscrambled as be_aas_file.c does); a point's area
is its cluster, found by the bots' own tree, a player's middle above it
for an item on the floor, or the nearest piece within 2 meters. The
portals with no door near them are exits too, "opening to a new area",
led to the middle of the nearest piece of the room beyond; "doors out"
became "ways out". The second level has 37 areas, its start room none
of its things and one opening out; the first level 33, its start cell
the Luger alone. A map with no bots' file keeps 0065's areas. The
explored file is marked "bots".

### 0068 Spots that do nothing yet

The tester, in the second level: a spot T named unlocked nothing when
walked onto, and one T had named went from the list once reached. Many
of those spots are ai_triggers that start switched off (spawnflags 1):
the script wakes them later - in Castle Keep once 10 of the 11
soldiers of the first part are beaten, and 8 of the 10 of the next - and
until then walking onto one does nothing; T had it as done once stood
on.

The game now tells the client each brush model's trigger state in a
configstring of its own, CS_ETA_TRIGGERS (just past CS_MAX), every half
second: 'a' a trigger that works, 'o' one switched off, 'x' anything
else, '-' nothing, a trigger used and gone (G_AccessibilityTriggers in
g_main.c; a trigger switched off has no model index yet, so its "*N"
name is read). The unlock tracer records which ai_triggers start off
and follows what wakes them; the script reader keeps "accum N
abort_if_less_than K" before an alertentity, and the soldiers whose
death calls that event are counted. A spot switched off is said "not
working yet: it works once K of the N soldiers of this part are
beaten", or "something else in the level wakes it first"; it is done
only once its trigger has gone; and "A spot that unlocks a door works
now. T finds it" is said when one wakes.

### 0069 Where the soldiers come in

Loaded from the tester's own save of the second level: all eleven
soldiers of the first part beaten and the keep entered, the next door
waits for 8 of the next 10 - and none of those 10 were in the level
yet. They come in when the player walks into a room (the ai_triggers
calling the player's events that alert them, or a spawner's event that
does). So for each soldier the count waits on, the tracer follows what
brings that soldier in (its spawn, alerted) back to the places the
player walks to, and lists them as "Spot where soldiers come in", done
once their trigger has gone like the others. Where one stands at the
same place as a spot that unlocks a door, the door's comes first.
"Spot " now marks every place walked onto for T's "Walk onto it", and
one that wakes is said by its name.

### 0070 Things in a doorway

The tester, in the keep's upper corridor: T listed one thing there that
could not be reached at all. It was the wine room's "Spot where
soldiers come in", on the floor below: its trigger stands in the wine
room's doorway, a portal between two of the bots' clusters, so in no
area, and a thing in no area was counted in the player's own if within
10 meters - through the floor. CG_AccessibilityAreaHolds now puts a
thing in a doorway in the areas just either side of it, 48 and 96 units
out; only a thing with no area anywhere near is still counted by the
player, and then only on the same floor.

### 0071 Doors as the game has them now

The tester, in the courtyard, an area with ten ways out: each led to the
same locked door. The client knew a door locked only from the map's
"key" -1, read once: a door locked or unlocked later by a target_lock,
or one only a switch or the story opens (KEY_LOCKED_TARGET, the bridge
doors among them), was said as one that opens, and the way was found
through it. The game's configstring of 0068 now carries each door too:
'L' locked, 'S' opened only by a switch or the story, 'd' one that
opens by hand or stands open now. CG_AccessibilityDoorModel answers from
it, so F, X and the way (whose walls are the closed doors that do not
open) all follow the doors as they are. X lists a door that does not
open after the ways that can be gone through, and says one a switch
opens as "opened by a switch or by what happens".

### 0072 Pieces too small to be rooms

The tester: one step out of area seven was another area; should an area
not be a room with things in it? The bots' compiler cuts a cluster at
every narrow opening, so a stair, a ladder's shaft or the landing
between two doorways was an area of its own: ten of the second level's
37 had less than 16 square meters of floor. ETA_BspAreas_MergeSmall
(src/accessibility/map/bsp_areas.c) joins each such piece to the
biggest area it opens onto with no door within 128 units of the
opening, three passes for pieces that open only onto other small ones,
and numbers the areas again. The second level now has 31, its courtyard
seven ways out instead of ten. The explored file is marked "rooms2", so
it starts again once.

### 0073 Explored areas carried over

The tester, told the explored areas would start again with 0072: "but
you have my game saved for that". So a "bots" explored file is no longer
dropped: ETA_BspAreas_FromBefore gives the room each old piece is part
of now, its area and spot lines are moved there (two joined: the first
numbered keeps its number), and the areas are numbered again 1, 2, 3 in
the order they were found. It is saved as "rooms2" from then on.

### 0074 What opens a locked door, from the door

The tester, at a locked door: there is a switch for it, but T lists only
the area's own things, and the switch was in another. X now says what
opens a locked door out of the area and O leads there: "locked, a switch
opens it ... O leads to the switch", or "locked, a spot unlocks it ... O
leads to the spot", with why it does not work yet if it does not (the
unlock tracer now keeps the door each spot was found for,
CG_AccessibilityUnlockSpotForDoor). T lists that switch or spot with the
area's own things. One that is through the door, on its far side and in
another area - a door that unlocks once the player comes to it from
there - is said "locked from this side: what opens it is on the other
side, so find another way round", and not led to; a switch set in the
wall beside the door is on neither side, and is this one's.

### 0075 No way yet, crouch on a key, items not there

Three from the tester, still in the second level:

- Running in circles, with "Finding the way. A moment" again and again:
  from the wine cellar O led to the way out, beyond doors still locked.
  The search ended partial - every reachable square tried (the path
  finder now says so, ETA_PathFinder_AllTried) - and the player was
  turned toward the wall nearest the way out, and the search began again
  every five seconds. CG_AccessibilityMarkerUnreachable: O now says "No
  way to the way out from here yet: a locked door is in between, or a
  part of the level not open yet. X says what opens the doors here, and
  T what is left to do", and does not turn.
- Crouch held could not be done with one hand on the keys that move:
  C crouches and C again stands (accessibilityCrouch, its own key number
  on +movedown, bind generation 20, taken over from +movedown).
  "Crouched" and "Standing" are said as PMF_DUCKED changes, whatever
  made it, and "Too low to stand here" when a ceiling keeps the player
  down after C.
- Ammo T listed that was not there: an item with a targetname is not in
  the level until fired (FinishSpawningItem) - most often from a crate
  broken open - so it is named "..., inside something to break" (or
  "comes later in the level"), "Break what it is in first" within reach;
  and ammo or health the player is full of stays where it is walked
  onto (BG_CanItemBeGrabbed), so it is said "you carry all you can of
  this, so it stays here until you use some".

### 0076 What an area is like; things O cannot reach

The tester: why does T show things that cannot be reached, and why is
there no saying where one is but coordinates? No map of the campaign
names its places (no target_location in any of the 26), so an area is
now said as what it is like: how big, by the floor the bots' file has
to stand on (ETA_BspAreas_Floor: "a small room" under 25 square meters,
"a room", "a large room" under 300, "a very large space"), and how high
up in the level the player is, between the lowest and highest floor of
all its areas ("low down", "halfway up", "high up in the level"). F1:
"In area 3, a large room, high up in the level, of 5 explored", and the
same on coming into a new area.

T lists what the map lays out in the area, some of it out of reach from
where the player is: a health pack on a tower top of the courtyard, 8
meters over the highest square the search reached. When O finds no way
to a thing (0075), the thing is marked for that area for three minutes:
T lists it after the rest, saying "O found no way there from this area:
it may be up high, behind a locked door, or reached from somewhere
else".

### 0077 F at what cannot be taken; where on J

The tester pressed F at a weapon on the floor and nothing happened. The
game only lets a player take ammo, health, or a weapon already carried,
when they are not full of it (BG_CanItemBeGrabbed): F turned to it,
pressed use, and nothing was said. Now F says "You carry all you can of
this, so the game leaves it here. Use some, and come back", and does not
press. And the tester does not use the F keys: where they are (F1) is on
J as well, bind generation 21, J having been let go of in the fifteenth.

### 0078 What soldiers drop goes after 30 seconds

The tester, on the weapon F would not pick up: it was likely no longer
on the floor - its sound was not heard - and the ammo was not full. A
weapon a soldier drops is taken out of the game 30 seconds after it
falls (LaunchItem, G_FreeEntity), and T, which lets a thing go only
when seen gone in plain view, kept it on the list. A thing first seen
as a dropped item (otherEntityNum2 1) is now let go of 30 seconds after
it was first seen, and said with the time it has left: "MP40, dropped,
gone in 12 seconds".

### 0079 The level's next step on T

The tester, past the door toward the wine cellar, could not get anything
to lead there: T lists the area's own things, and the cellar's spot was
in another. T now ends its list - or, with nothing left in the area, is
- the level's next step: the nearest place to walk onto, anywhere, that
brings the soldiers the way on waits for or unlocks a door, working now
(CS_ETA_TRIGGERS), not used, not one O found no way to, and not just
through a locked door out of the area. "In another area, the level's
next step: Spot where soldiers come in, ahead, 11 meters. O leads
there". The far side of a door now counts from past its slab, 20 units
(0074 had 48): the spot behind the keep's locked door, 40 units through
it, was taken for this side's.

### 0080 F opens a door that swung shut again

The tester got to the wine cellar's door and was stuck there. F, within
15 seconds and a meter of what it last used, says "Just used. F twice
quickly uses it again" and presses nothing - made for a button, which
pressed again works its door back. But the castle's doors swing shut on
their own after a moment, and on a slow walk through, the door was shut
again and F would not open it: a walker led there by speech alone took
five presses. The rule no longer holds for a door F used itself. And a
door looked at or walked into is said "Door, F opens it"
(hud_narrator.c), not "Door" alone, which the walker heard 55 times
against a shut one.

### 0081 No spots on T; each level its own explored file

The tester: "Let's not spoil the story of the game with spots." The
places to walk onto that unlock a door or bring soldiers (0066, 0069)
and the level's next step (0079) are no longer on T's list, and a spot
coming to work is no longer said: T is items, switches, things to break
and secret areas again. X still says what opens a locked door.

And the explored areas were lost: one file kept them for the level
played last only, so a save of another level loaded even once lost the
rest. Each level has its own now, accessibility_explored_<map>.txt; one
with none yet takes the old file's if it was that level's, and saves it
as its own straight away.

### 0082 The tram's buttons

The tester, on the last level of the first mission, rode the tram, fell,
and back at its button could not press it again, even pressed quickly.
Two things in the way:

- F's "Just used" (0080 had kept it for buttons): the tram's buttons
  send the tram each way in turn and are meant to be pressed again. It
  now holds only for a switch that works a door
  (CG_AccessibilitySwitchOpensDoorAt), which pressed twice works it
  back.
- The tram's buttons are invisible switches (func_invisible_user) the
  level switches off while the tram is away or on its way, spawnflags 1:
  F at one did nothing, and nothing was said. The game's configstring
  (0068) now has them too, 'U' working and 'u' switched off; F and T say
  "Switch, switched off for now" and F does not press it.

### 0083 The tram

The tester pressed the tram's button on the platform and the tram left
without them: it moves, so the areas and the way have no part of it,
and nothing said where it was. A script mover the level names "tram",
big enough to ride, is now on F's list as "Tram, walk in" (or "Tram,
moving") at its floor's middle - turned to, never pressed at, and not on
T's; J says first "You are in the tram, standing" or "moving. Stay
inside"; stepping in or out says "In the tram", "Out of the tram"; and
its coming and going within 40 meters are said: "The tram has arrived,
12 meters, ahead left. F turns you to it", "The tram is leaving", and
inside, "The tram is moving. Stay inside", "The tram has stopped".

### 0084 F turns to the tram after its button

The tester: is the tram on the list, to follow with F as usual? It was,
but F turns to the nearest, and at the station that is the button: the
tram, a few meters off, was never reached, and F again on the button
would send the tram back. Now within 15 seconds of F pressing something,
and for half a minute after a tram stops near the player, F turns to the
tram instead: "Tram. Walk in, and stay inside, ahead, 5 meters".

### 0085 F stays on what was chosen, the tram or not

The tester: the tram on F took away their key for being turned toward
what they had chosen while walking, as 1428 has it. 0084 turned F to the
tram after any press within 15 seconds, over a thing chosen with T or Y.
Now only when nothing is chosen, and only after a press within 15 meters
of the tram - its own button - or just after it came in.

### 0086 The tram on T, not F

The tester: the tram is a thing to step into, like an area, not one to
use; F is for turning to things as 1428 has it, so leave it so, and put
the tram on T's list - it is only for this level - when it comes. The
tram is off F's list (0083-0085 undone there), and on T's while it
stands near, the player not in it, wherever the player is: "Tram, walk
in, ahead, 5 meters. O leads there"; within reach, "Walk in, and stay
inside". Not counted with the area's things. Its arrival says "T finds
it".

### 0087 T lists what was come across; F uses what is in reach ahead

The tester, after 0086: the tram could no longer be called, and T listed
things in places they could not reach - "findable items spoil the story,
but what you can see when you are around it is closer to investigating".

- The tram on T's list, chosen, took F over: F at the button led to the
  tram (both the far and the near choice paths), and the button could
  not be pressed. Something to use within 3.5 meters and in front, within
  50 degrees (ETA_UseReachAhead), is now used by F whatever T has
  chosen.
- T's things, known from the map since 0049, are listed only once come
  across: within 15 meters and in sight (a trace from the eyes), or seen
  on K and J's list. The counts on F1 and J are of those too.

### 0088 The tram's buttons on T

The tester: easier if the button were on the list like the tram. At the
station the button's trigger fell in the next area, so T did not list
it. A switch within 256 units across, 400 up or down, of a path corner
the level names "tram..." is the tram's button: named "Tram button",
and listed by T within 30 meters wherever the areas take it to be, come
across or not, as the tram is: "1 of 2, Tram button, switched off for
now, ahead, 2 meters", "2 of 2, Tram, walk in, ahead, 5 meters".

### 0089 The tram button stays; T made again when something new is found

The tester: the button was gone from T in the tram, and the weapons of
the soldiers taken down on the tram were not on T. A pressed switch was
taken as done and left off T, and the tram's button is pressed again and
again, each way: it is never taken as done now. T's list was kept for
30 seconds unless the area changed, so things come across after T was
pressed were left off it; a count of things come across now makes the
list again whenever it goes up.

### 0090 A dropped weapon is its own thing

The tester, in the tram: the button was not on T, nor the weapons of the
soldiers just taken down. Something seen within 48 units of a thing
already known was taken for that thing, so a weapon dropped by the
tram's button was taken for the button: it was never listed, and as a
dropped thing goes after 30 seconds, the button went with it. A dropped
weapon now matches only the thing with its own entity, and nothing
matches one that has been dropped but that very weapon, still there.

### 0091 Get in the tram first, then press its button

The tester found the button on the platform, pressed it, and the tram
left without them: it goes a moment after the button is pressed, and
the button is in reach from inside the tram. With the tram stopped by
its button and the player not in it, T says of the button "get in the
tram first and press it from inside: the tram leaves a moment after",
the tram's arrival says "Get in first, then press its button from
inside", and F at the button says so and presses nothing; F twice
quickly presses it from the platform all the same, as calling the tram
from there needs.

### 0092 Ladders on X; the tram's stations named

The tester, at the tram's middle station, had a ladder to climb up and
another down, and found neither on a list; nor could they tell where
they were from "area 4". X had a ladder only as a way not yet tried,
gone from the list once passed by. Now each ladder that joins two
floors (its foot and top, as the way-finder links them) is on X from
whichever end is in the area, or within 15 meters on the player's
floor, with what is new, nearest first: "1 of 15, ladder up to a new
area, behind left, 8 meters. O leads there, then F climbs it", "ladder
down, ahead, 1 meter. F climbs it". A way not yet tried that is one of
these ladders is not listed twice. X's list is made again after a climb
of a floor in the same area. The tram's stations - the two ends of its
way and a corner with a button by it - are named by height, and J and a
new area say "by the middle tram station" within about 20 meters.

### 0093 F goes to the thing chosen, not the ladder beside it

The tester: whatever was chosen on T, F did something else - by a
ladder, F climbed it. A ladder in reach and nearer than anything else
was climbed before F looked at what T, Y or O had chosen. Now a thing
chosen (other than a ladder) is turned to and used first when it is in
F's reach, and a ladder is not climbed while something else chosen is
within 4 meters. With nothing chosen, or a ladder chosen on X, F climbs
as before. At the tram's middle-station ladder, the glass chosen on T
four meters off: F turned to the glass.

### 0094 Rooms, corridors and halls

The tester, told only "Indoors" wherever they were inside, asked for
rooms and corridors said as they walk into them, as the tram is. The
place classifier (src/accessibility/navigation/place_classifier.c), made
for Enemy Territory's streets, now reads a place under a roof by how far
the floor runs each way through the player: long and narrow, a corridor
with the way it runs; wider than 10 meters both ways, a hall; else a
room, with its size: "Corridor, north to south", "Room, 4 by 4 meters",
"Small room, 3 by 3 meters". Rooms and halls are one place for the vote,
a corridor another; a room through a doorway of another size - by more
than 40 per cent and 2 meters - is said too. The map survey still sees
them all as a building, on an upper floor or not; the status no longer
says "Outdoors" before them.

### 0095 Walk tests: glass kept out of the way, doors said with F, places not repeated

Step 1 of the navigation plan: measuring before changing.
`accessibilityNavSweep [pairs] [open] [first]` searches the way from a
place in each area to a place in every other, as O does, and prints an
ETASWEEP line for each: found, partial or failed, the way's length
against the straight line, and the time taken. On Escape1, with every
door taken as open, all 600 ways were found, none over a quarter of a
second: the search is sound, and what goes wrong is on the walk. Walk
tests - a test player that follows only the speech, walking with W held
and stopping at a turn, a wall or a door - found, on the Tram level:

- The way went through breakable glass: the traces see only the map's
  own walls. The player was turned to the window 96 times. Now every
  solid thing to break in sight is in the way, as a door locked shut is;
  only when there is no way round does the way go through it, said "The
  way goes through something to break. Break it to get through: T lists
  it", at most every 20 seconds.
- Walking into a closed door said only "Door", thirty times, and the
  player stood there. The crosshair's door is now "Door, F opens it",
  and the same word again only after 5 seconds.
- Between two rooms of different sizes, "Room, 4 by 10 meters" was said
  thirty times. A place said in the last 20 seconds is not said again.
- "Small room, 1 by 8 meters" was a passage: a place under two meters
  across and at least twice as long is a corridor.

All nine walks reach their target now; one, from the upper station down
past the glass, still turns back and forth at an opening.

### 0096 Turns said in time; past a turn said; open doors not shut

Walk tests on the Tram level, nine ways of 20 to 73 meters, with a test
player that stops the moment it hears a turn. A turn was said 2 meters
before it - a quarter of a second at a run - and walking on past it the
way said "back", then the next turn the other way: round in circles.

- The turn is said half a second before the player reaches it at the
  speed they walk, and never later than 2 meters before.
- Walked on past it, still going the way they were - more than 2
  meters, less than 8 - "Past the turn, 2 meters back. O turns you to
  the way", once. Turned at the corner as told, nothing is said.
- A door standing open, or swinging, is not "A door: F opens it" when O
  turns the player to the way: F would shut it, and the test player
  shut one door in its own face again and again. The crosshair says
  "Open door" or "Door, moving" for them.

All nine ways are reached; the slowest of them, past the upper
station's glass, went from 192 seconds to 99.

### 0097 A hatch shut over a ladder; every switch of a door

The tester, at the tram's middle station: the power is down below, and
another button opens the way down. Under the station a turning door lies
flat over the last ladder down - a hatch - and two switches open it: one
under it, one by the foot of the ladder above. X said that ladder as "F
climbs it" with the hatch shut. Now a door shut across a ladder's top or
foot is said with it: "ladder down, ahead left, 2 meters, a hatch shut
over it: a switch opens it. O leads to the switch, then F presses it",
and the switch is chosen as a thing, so F at it presses it rather than
climbing the ladder beside it; a door's switch chosen by X is a thing
for F too. Only the first thing that opened a door was kept, and the
switch under the hatch was passed over as its own handle: now up to
four are kept, and of those standing apart from the door the nearest
the player is the one. Pressed, the crosshair says "Open door".

### 0098 Stairs that say where they go

The tester: stairs have no numbers, and which one leads where is not
known. X listed stairs only until they were tried, as "new stairs down",
and from the bottom of a flight walked down still said "stairs down".
Now stairs found stay on X once tried, as the ladders do, and each is
followed a step at a time from where it starts until the floor runs
level, or to a wall where it turns. From the end the player is nearer
it says which way it goes, how far, and what kind of place is at the
other end - "stairs up, 4 meters up, to a corridor, north-east to
south-west, right, 5 meters" - with "in area 3" or "in a new area" when
the far end is in another area: both ends of a flight are often in one
area, and the area alone said nothing. O leads to the near end. A place
under two meters each way - a landing, a turn of the stairs - is no
longer said as "Small room, 1 by 1 meters".

### 0099 The first station, the last, and where the level began

The tester: how to know the first building, the middle station, or the
last place to go. J named the middle station, but not which end the
others were, and nothing named where the level begins. The top station
of the line is now "by the upper tram station, the first", the bottom
"by the lower tram station, the last" - the level's way out is past it
- and within 12 meters of the level's start, on its floor, "where the
level began". "The way goes through something to break" was said as the
way through a breakable was looked for, and at the lower station no way
was found after it: it is said now only once that way has been found.

### 0100 Areas far too big are cut into places

The tester, at the middle station: "area 4 was the first building with
the big space; now I am in the middle of the station - another place".
The areas are the bots' rooms (their file's clusters), and a cluster is
cut only at doors the bots must open: on the Tram level one ran from the
first building's yard down the whole line past the lower station, 5,400
square meters. The middle station was the first building's area, and its
doors - a door inside one area joins no two - were on no list.
`ETA_BspAreas_SplitLarge` (src/accessibility/map/bsp_areas.c) now cuts a
room over 600 square meters, or longer than 60 meters, into pieces:
grown from the biggest floor not yet taken, out to 20 meters along the
way, never through a door, again until all of it is in a piece; each
piece is an area, with an opening where two touch. The Tram level has 73
areas, not 24; at the middle station, "New area, area 3, a large room,
halfway up the level, by the middle tram station. 11 ways out", and X
lists its doors, openings, ladders and the hatch. The areas a level
had before are numbered again where they were cut. `accessibilityNavSweep
areas` prints each area's box, floor and ways, `ladders` each ladder.

### 0101 F stays on the thing chosen; a ladder's foot off its face

The tester: F turns to the nearest thing instead of the one chosen, and
O the same. Anything to use within 3.5 meters in front was used before
the choice was looked at - added for the tram's button before the button
was on T - and what O led to was F's for only two minutes. Now the thing
in reach in front comes first only with nothing chosen, or the tram; and
the choice is F's for fifteen minutes, until it is done or another is
chosen.

Below the middle station O said "No way to tram button from here", with
two ladders between. A ladder's foot, where the way-finder steps on and
off it, was 16 units out from its face: the way down the platform's
ladder landed against it, where no step could be taken, and the search
ran out. It is 28 units out now; the way up from below the station is
found, and a test player climbed it to the platform in 35 seconds. The
other walks on the level were reached as before, the one past the upper
station's jump in 34 seconds rather than 180. `accessibilityNavSweep
route x y z x y z` prints one search, its points and their kinds.

### 0102 Out of the power room: ladders on the way, and the hatch from below

The tester: how to know the platform can be reached from below, to get
on the tram again. The map has the way - up through the hatch, up the
next ladder, across the floor above, down the platform's ladder - and
the way-finder finds it, but walking it a test player was stopped at
each step:

- At the foot of a ladder the way takes it heard only "Metal wall":
  "Ladder here: F climbs" came only after holding against it. Now it is
  said as soon as the player reaches the ladder the way takes - "Ladder
  here, the way goes up it: F climbs" - the ladder the way gets on at,
  not the one just climbed.
- F there turned the player to the ladder instead of climbing it. F now
  climbs the ladder the way takes first, from up to 3.5 meters off it,
  the climb walking the player onto it.
- Under the hatch the climb stopped with "Climb stopped", and F on a
  ladder only stopped the climb: nothing pressed the hatch's switch, on
  its underside. Now "A hatch is shut above you: F opens it", and F
  turns up to it and presses it; "Open door", and F climbs on.
- X below the hatch said "a switch opens it. O leads to the switch":
  the switch by the ladder above, out of reach. From below it says
  "ladder up, a hatch shut at its top: climb it, and F at the top opens
  the hatch".

The test player climbed from the power room through the hatch and up to
the floor above the platform in a minute.

### 0103 The edge guard: never over a fall that kills, every way, and steep slopes

The tester: "I am getting lost, falling down continuously." The edge
guard let go of W at a drop that would hurt - "Edge. Drop 20 meters. W
again goes over" - and W pressed again there, out of habit, went over,
whatever the drop. It guarded only walking forward, and nothing at all
on a slope too steep to stand on, where the player slides off with no
say in it: a test player went down a station roof a ledge at a time and
over its edge.

- A fall that would kill - by the game's own falling damage, or with no
  floor found below - is never gone over by pressing the key again:
  "Edge. Drop 20 meters, a fall that would kill you. Stopped". Jump,
  held, still goes over, for the way's own jumps.
- Backing, and side-stepping, are guarded as walking forward is: the
  way the player is going is taken from the keys held, or how they move,
  and every walk key is let go.
- A slope too steep to stand on just ahead, with a fall that hurts below
  it, stops the player as an edge does: "Edge. A steep slope you would
  slide off. Stopped".

### 0104 Stairs numbered; the end of a flight said

The tester: "I don't know which stairs I climbed up or down, and if I
have done it." Stairs are now numbered in the order found - kept with
the ways found, so the same each time the level is played - and X says
"stairs 2 up, used before, 4 meters up, to a corridor". At the end of a
flight walked - off the stairs a moment, on the ground, two meters or
more up or down from where it began - "Top of stairs 2, 4 meters up",
or "Bottom of stairs 1, 4 meters down", and those stairs are marked as
used.

### 0105 The tram's arrival said, with the station

The tester, riding the tram to the middle station: nothing was said
when it got there. Whether the tram was moving was taken from its way's
kind alone, and a way that has ended keeps its kind: the tram stood at
the station still "moving", and its arrival was never said. It is
moving now only while its way is under way. Stopped, inside it: "The
tram has stopped, by the middle tram station. J says where you are"; J
in it: "You are in the tram, standing, by the middle tram station".

### 0106 The tram's door

The tester: going to the tram, "I heard a metal wall instead; it didn't
tell me I was inside." T's "Tram, walk in" and O led to the tram's
middle, and the way-finder, which sees only the map's own walls, led
straight at its side. The tram's way in is now found from its shape:
from outside each side, a body's width at a time, tried into it at its
floor - two widths in a row that get through its wall are its door, the
one nearest the player kept until the tram moves. At the middle station
it is on the platform's side, a meter and a half east of the button. T
and O lead to it; there, "Tram door here. Walk in, ahead"; inside, "In
the tram", and J "You are in the tram, standing, by the middle tram
station". The edge guard's steep slopes are the map's own ground only:
inside the tram its slanted sides stopped the player as a slope.

### 0107 Areas named, not numbered

The tester: finish with area numbers, and use real places from the game
data. The levels name no places - no location entities, only a few
script names no player ever hears - so each area is named by what kind
of place it is (the place classifier, at where the player came into it,
or its middle) and the first of what marks it: the level's start or a
tram station, the way out, a ladder's foot or top, stairs, or how many
ways out it has. "New area: the corridor with stairs down", "Back in the
room with a ladder up", J "In the alley by the middle tram station,
halfway up the level, of 4 areas explored", X "The corridor with stairs
down. 2 ways out...", "door back to the hall with the way out", and
semicolon's list. Two areas of the same name keep their number after
it: "the corridor where the level began, 2".

### 0108 Climbing down a ladder under an edge

The tester: climbing, "it keeps climbing and doesn't stop", and they
did not know whether the top had been reached. On the middle station's
roof, F at the top of the ladder down to the room below backed the
player off the edge at a run: the ladder is under the roof's lip, and
the player dropped a meter past it, missed it, and fell eleven meters,
losing half their health. The climb now backs off such an edge at a
walk, and pushes toward the ladder the moment the feet leave the edge:
the game catches it, and the climb goes on down to "Bottom of the
ladder". "Top of the ladder" and "Bottom of the ladder" hold the other
callouts back a moment, so the next one does not talk over them.

### 0109 The climb says how far

The tester asked why a climb took so long. The game climbs about three
meters a second whoever is climbing, so the middle station's ladders, 9
to 12 meters, take 3 to 4 seconds; with nothing said in between, a climb
sounded endless. "Climbing up" and "Climbing down" now say the height
too, "Climbing up, 9 meters", from where the player stands to the
ladder's other end.

### 0110 Down through the hatch to the power room, and back up

The tester opened the hatch over the middle station's power room and
shot the soldier below through it, but could not get down. Four things
stood in the way, found by climbing it in the test game:

- The ladder is painted on both faces, and a clip brush covers its back:
  the game climbs it only from the shaft. Its foot and top were put on
  the back, behind the wall, so "climb down" walked away from the
  hatch. A ladder's ends now go on the face a trace from in front
  finds as a ladder, the face the game climbs.
- At the top with the hatch open, the crosshair was on the hatch, and F
  used it - swinging it shut - instead of climbing. Standing at a ladder
  with an open hatch at it, F climbs.
- At the foot, held on the ladder by the game, F said "Opening the
  hatch" five meters below it. Only within reach of the hatch now.
- Climbing up to the shut hatch, nothing was said for twenty seconds.
  Held there a second, "A hatch is shut above you: F opens it". F opens
  it while still facing the ladder - turned to the switch, a little
  behind, the player had let go and dropped - and F again climbs on,
  rather than "Just used".

The test player then climbed up and down through the hatch three times,
about two seconds each way, without a fall.

### 0111 The hatch switch on T, named for the hatch

The tester asked why the hatch switch and the power switch were not on
T. The hatch's switch is set in the wall of the room above the power
room, a meter from where the tester stood; its middle, in the wall,
was taken for another area's, and T lists only the area's things. A
thing within ten meters and in sight is now on T wherever the map puts
it. A switch on the far side of a shut door or hatch is not: the one
under the hatch had been listed from the room above, where F could not
reach it. A switch for a door lying flat is "Switch for the hatch".

The power switch is on T once seen, as everything is: from the power
room, or from above through the open hatch.

### 0112 A door's switch comes back on T while its door is shut

The tester: the hatch switch disappeared from T, even after loading a
save with F9. A switch was done for good once pressed, and what is done
is kept for the level, through loads. The hatch is a toggle - it stays
open until the switch is pressed again - and loading a save from before
had it shut, with its switch still gone. A switch that works a door is
now on T while its door is shut and off it while the door is open, as
the game has the door now: tested pressing it, then loading the save
made before, and T had it again.

### 0113 Down through the open hatch

The tester opened the hatch with its switch and still could not get
down to the power room, for the soldier's weapon or the power switch.
Followed as they would, with X, O and F:

- F, once the hatch was open, pressed its switch again and shut it. A
  switch whose door is open now is left out of what F turns to, and
  facing it F goes on to what else is near; F twice quickly still
  presses it.
- X listed the open hatch as "door to a new area", and O stopped the
  player beside it. A hatch over a ladder is no way of its own now -
  the ladder is - and X's ladder says the hatch only while it is shut.
- At the hatch, "Ladder here, the way goes down it: F climbs", and F
  climbed the ladder up to the roof, a meter nearer, twelve meters up.
  F now takes the ladder the way goes by first.
- The hatch opens by standing up on its hinge, a metal wall over the
  ladder's head, where its top had been put: the climb walked into it.
  A ladder's top on a hatch moves across the hatchway, to the side the
  ladder is climbed from: the player steps off that edge facing the
  ladder, and the game catches it.

The test player, from the switch, was led down to the power switch in
two seconds of climbing.

### 0114 From the last tram station to the end: the ladder, the jump, the crawl

The tester, at the last tram station, remembered having to jump over
something and crawl into a hole in the wall, and the guide knew no way
on. The map's own navigation data has it: a ladder up from the corridor
beside the station to a balcony; at the balcony's south end a two meter
gap, jumped across westward into an upper room; on the left at once a
low opening behind a metal fence to break, crouched into; a three meter
drop into an air duct, crawled south; a five meter drop to the floor,
and a low tunnel crawled west, behind a second fence, into the rooms
before the end. The way now finds all of it:

- Gaps are jumped: where the next square has no floor, or only one far
  below, a square two to four further on at about the same height is
  tried for a running jump, with room over the top of the jump
  (navigation_system.c, ETA_PathFinder_SetLeap; ETA_RouteLeap).
- Drops as deep as do no harm - the game hurts a landing past about six
  meters - are walked off, costing as much as a jump, so only when there
  is no other way.
- A ladder's top is taken only where it is reached from the ladder's
  head with no wall between: the balcony ladder's had been put in a
  room behind its wall, behind a door only the soldiers open. Then
  nearer the ladder, for a ledge no wider than its top; and each end is
  moved clear of the walls by the player's own width.
- F climbs the ladder found by touch when it is the way's own, and the
  way's when it is not; a climb found from the map first walks to where
  the map says to get on, then turns to the ladder; and brushed against
  from the side, the climb no longer stops at once with "Off the
  ladder".

The fences are things to break: the way says "The way goes through
something to break. Break it to get through: T lists it".

### 0115 A meal eaten to the plate is not offered

The tester, at 90 health in the village, could not eat the food on a
table, and was told "You carry all you can of this". A hot meal is eaten
in two goes, as much as the player needs each time, and then leaves its
plate where it was: the game keeps the plate as the same item, marked
used up, and never lets it be taken. F turned to the plate and said the
player was full. Used-up meals and drinks are now left out of F, T and
what is said round about. Tested: at 90 health a whole meal is eaten,
to 100; eaten to the plate, F and T go on to what else there is.

### 0116 O goes on when the way out is shut; places named by what is in them

The tester, in the village: O was to lead the way on, but led nowhere,
and they had to use X all the time. The level's way out is shut until
the story opens it, and O said "No way to the way out from here yet".
Now, when the way out cannot be reached, O says "The way out is not
open yet. On to the nearest place not explored" and leads to X's first
entry; O again goes on to the next.

They also asked for every part of a level to be named, as in the Enemy
Territory mode, and where the game names nothing, by how it looks. Areas
are now named by the map's own furniture in them, read from its
surfaces: beds a bedroom, bunks a bunk room, a stove or sink a kitchen,
pews a church, tombs or bones a crypt, wine racks a wine cellar, hay a
barn, a generator a generator room, a desk, radio or telephone an
office, books a study, armchairs or a fireplace a sitting room, tables
and chairs a dining room, crates and barrels a store room. Outdoors the
ground is said - "the snowy square", "the grassy alley" - and a truck,
a cart, hay, sandbags or trees mark the place. A plain room under the
roof is the attic, one above the ground floor upstairs. In the village:
two wine cellars, a crypt, a barn, a study, a generator room, a bedroom.

### 0117 What is explored follows the saves

The tester asked for explored places to be remembered from a save, not
kept on through a death. What is explored - the areas come into and the
ways found - is now copied when the game says it is saved, and loading a
save gives back that copy: what was explored after the save is
forgotten, as the items taken after it are back. Loading a save of the
same level restarts it in place, without the cgame starting again, so
the map restart takes the copy back too. A level entered fresh, not from
a save, is explored anew. Tested: explored two areas, saved, explored a
third, loaded: two.

### 0118 Things not found yet: how many, and O into their rooms

The tester asked how to find the items missed along the way, when they
could not get into some places properly. T lists only what has been come
across, so nothing is given away. Now how many of the map's items and
treasures have not been come across is said too - never what or where:
"3 things left here: 2 items. ... 3 things left in the level, and 28
not found yet". And O, with the way out not open yet, leads first into
the nearest room that still has things not come across - to the room's
middle, not to the things: "The way out is not open yet. On to the
corridor with 6 ways out: 2 things not found yet there". Once in the
room the things come into sight, and T has them. With none left, O goes
on to the nearest place not explored, as before. Secret areas, things
that come later in the level and things shut inside something to break
are not counted.

### 0119 O no longer turns you round in circles

The tester: O rolled them round in circles instead of leading through the
openings. In the village a test player led by O alone went round and round
at the switchback stairs on the way to the wine cellar: with the way's
next corner a step away, O faced the corner and said "1 meter, then back";
turned there, the next O said it again. With the corner closer than about
a meter and a half, O now faces on past it, and says no turn. And O's lead
into rooms with things not yet found goes only to rooms not yet been in: a
room been in whose thing stays out of sight - up high, behind something -
was led to again and again. An area's name is now the same each time it is
said, from the first time: worked out from another spot it had come out
otherwise - "the corridor" while O led there, "the wine cellar" on
arrival. A test player led by O alone then went from the start to the
wine cellar and on into new rooms.

### 0120 Marker forgotten when a save is loaded

The tester: after a death, a marker set on a place that could not be
reached was still there once the save was loaded, and had to be removed by
hand. A save of the same level is loaded by restarting the level in place,
without starting the cgame again, so the marker lived on. Now when the
level restarts the marker and the way to it are forgotten, without a word.

### 0121 The game starts after a crash or a force quit

The tester: after the game froze and was force quit, it would no longer
open at all. The game leaves a file, iowolfsp.pid, while it runs; found at
the next start, it asks in a window of its own whether to start with safe
video settings, and waits for the answer. On the Mac that window can open
behind everything, where a screen reader player does not find it, and the
game seems not to start. The question is no longer asked: the game notes
it in the console and starts as usual.

### 0122 O leads through the openings first again

The tester: O no longer led through the openings as it had, but to a
room with things not found. With the way out shut, O now goes on to the
nearest opening not explored, as X's first, while there is one anywhere;
only when everything has been explored does it lead to the rooms with
things not yet found. And a test player led by O alone in the village
went round in circles three ways, now gone:

- An opening to a new area was "reached" three metres short, still on
  this side, and O led to it again and again. A way into a new area is
  now reached on coming into that area.
- Facing on past a turn a step away cut into a doorway's frame. It now
  faces past the turn only where the straight line round it is clear.
- The way went down through a hole in a floor, three metres, no harm,
  but facing never turns a player off an edge, so O turned them to the
  openings either side. Where the way drops more than two metres just
  ahead, O now faces it and says "It drops 3 meters here, no harm: walk
  on off the edge".

The test player then went from the start through the rooms and the
cellars, down through the hole and on, the village's first objective
done on the way. The tram level's walks still pass.

### 0123 No drop loops

The tester, going for a rifle on a walkway in the village, kept climbing
the same ladder. From the top, the way dropped four metres back into the
street, and from the street went up the ladder again. A drop deeper than
a storey is now taken only when there is no way on foot, as a jump is.
And "It drops here" is no longer said on a ladder, or with the way going
down one.

### 0124 Switches through relays; O on past ways with no way

In the first catacomb level nearly every switch opens its door through a
relay, and the switch was found for one door in ten: X said "opened by a
switch or by what happens", and O could not lead to it. Relays are now
followed, three deep, and all ten doors have their switch. With the way
out shut, an opening O finds no way to is said once, "On to the next",
and put last on X's list; from the same spot, after one round, O stops
and says a jump, a switch or something to break may be what is needed.
Before, it said "No way" a hundred and seventy times. And O can no longer
call itself round without end.

### 0125 Openings on the floor; a start out of the corner

In the second catacomb level an opening's spot was worked out at the
height of its top, four metres up, and no way was ever found to it: it
is now put on the floor beyond. And a player squeezed into a corner,
their square in the walls on two sides, had no way at all from it: a
clear square is now looked for up to two squares away. A test player led
by O alone went through eight rooms of the level.

### 0126 The way keeps to the middle of narrow walkways

The way to the rifle runs along the top of a wall 1.8 metres wide with a
five metre drop beside it, and the way ran along the very edge: the test
player stepped off again and again. A square with a drop within half a
square of its middle now costs three squares more, so the way keeps to
the middle. From the tester's save the test player then reached the
rifle. The tram level's walks still pass.

### 0127 O faces the player across a jump

The tester jumped, as a sighted player, by facing the far side and
holding forward with jump. With a jump just ahead on the way, O now
faces the player straight across it, to where it lands, and says
"Facing across the jump over, 2 meters. Hold W and press space". The
callout coming up to it says the same: "Jump over, ahead. O faces you
across; then hold w and press space". Not at a closed door the way goes
through, which in the first catacomb level was taken for a jump.

### 0128 No turning back after a turn by hand; menu tabs said

The tester wanted no time after which they were turned to something.
The lock by itself turned the view back onto an enemy two seconds after
a turn by hand. Now a turn by hand lets go of that enemy - the one the
lock was on, or the nearest in sight - for as long as it stays in sight;
another enemy can still be locked on to, and U still turns to any.

And the menus: the Controls page shows one tab's settings at a time -
Look, Move, Shoot, Misc - and the tester, reading down it, heard Look's
settings and the other tabs' names, and took that for the whole menu. A
button that shows a set of the menu's items in place of another is now
said as a tab: "Move, tab: Enter shows its settings", or "Look, tab,
open: its settings are below"; and Enter on it says "Move open. Down
reads its settings".

### 0129 The jump on the way is made at the edge

The tester, faced across the spike pit, held W and jumped, and fell in:
the edge guard let go of W three metres short of the lip, and the jump
was made from standing. With the way's next step a jump, and the player
going toward where it lands with W held, the edge guard now leaves them
be, and jump is pressed for them at the right moment: at the lip of a
gap, or at the square before something to jump up onto or over. A jump
already held is let go a frame first, as the game will not jump again
while it is held. O and the callout now say "Hold W: the jump is made
for you at the edge". A door the way's squares took for something to
jump over is no jump: it was faced, and said, again and again.

### 0130 The jump is the player's; O's facing holds

The tester did not want the jump made for them: they jump with space,
held with W, as before. 0129's pressing of jump is taken out; the edge
guard still leaves them be while they go toward the way's jump with W,
and O says "Hold W and press space" again.

What they meant by a time limit was O's facing: turned across the spike
pit by O, they were not kept facing it. Turned to something by O or F,
no enemy's lock took the view before six seconds were up, and then one
could. Now the facing holds until they turn by hand, press U, or walk
four metres from where they were turned. Shooting, U, and the lock
taking an enemy at any other time are as they were.

### 0131 A sound says when to jump

A sighted player jumps a gap by running at it and pressing jump at the
edge; the tester, who played that way, needed only to know when. Running
at a jump on the way - facing where it lands, W held - a short sound,
two quick rising high notes (jump_now.wav, made with the other cues by
release/make-cue-sounds.py), plays once where a sighted player would
press jump: at the lip of a gap, or at the square before something to
jump onto or over, early by the time it takes to hear it and press.
The jump is the player's own. O and the callout say "Run at it with W,
and press space at the sound". It plays at the bump sounds' volume.

### 0132 Ticks say how near an edge is; stairs are walked

The tester heard how deep a ledge was, never how near, and so could not
tell when to jump the spike pit; the jump sound alone did not help.
Walking toward a drop with W held, a soft low tick (edge_tick.wav) now
plays again and again, quicker the nearer the edge: from about three
metres out, every 0.4 seconds, to every 0.07 at the lip - as a car's
parking sensor. It plays at the bump sounds' volume.

And the tester was told to jump up stairs it was simpler to walk up: the
way looks a square at a time, and two risers in one square were taken
for a ledge. A step between, at the square's middle, no more than a
step above the one and below the other, now makes them stairs.

### 0133 The edge said in metres

The tester wanted to be told in metres how near the edge was, and then,
very near, how deep: not a ticking sound, nor a sound to jump at.
Walking toward a drop deeper than a step or two with W held, "Edge in 3
meters", then "2 meters", then "1 meter" is said, each once as it comes
nearer; the drop warning, "Ledge ahead, 4 metres down", says how deep
when very near. The ticks and the jump sound of 0131 and 0132 are taken
out, and their sounds from the pk3. O says "Run at it with W; the edge
is said in meters".

### 0134 Only "1 meter", where it is close enough to jump

The tester wanted one message where they are close enough to jump, not
a count down from three: "1 meter" is now said once, walking toward a
drop with W held; the drop warning says how deep. O says "Run at it with
W, and press space at 1 meter".

### 0135 The lock on enemies as it was

The tester found the lock on enemies broken, and asked for it as it was.
0128's letting go of an enemy turned from by hand, and 0130's holding of
O's facing against the lock until a hand turn or a walk away, are taken
out: a turn by hand keeps the lock off two seconds, and a thing turned
to keeps it off six, as before.

### 0136 T lists every pack; O to a locked door's switch; jumps only over gaps

In the catacombs the tester found health and ammunition that T did not
have. Things within half a meter of each other were taken for one: a
weapon by its clips, two packs side by side, listed as one. An item is
now the same as another only by its entity, or, for one the map put in
and not yet seen, by its name and where it is. And an item T took for
gone - its place in view, the game not sending it - is listed again as
soon as it is seen: the view was looked through doors, so packs behind
a shut door were taken for gone. The view for that now stops at doors.

O, facing a locked door whose switch is elsewhere, says how far and
where the switch is, and O again leads to it; F presses it there.

The way jumped wherever the next square was not walkable: over candle
posts, rubble and a door's sill under the last door of the first
catacomb level, and the tester did not know which jumps were needed. A
jump across is now taken only where there is a gap, somewhere between
with no floor within a step or two below, and never through a locked
door. The jump over the spike pit stays.

### 0137 A pressed switch stays on T

The tester pressed a door's switch, lost their way, and could not find
the switch on T again: once pressed, or once its door was open, it was
taken off the list for good. A switch pressed now stays on T, after the
things still to do, said "pressed already", or "pressed already, its
door is open", and "F presses it again" near it. It is not counted in
the things left. Its door shut again, it is a switch to press as before.

### 0138 O to the switch that opens the way out

In the first catacomb level the tester found the journal and was told
to find the exit; O said the way out was not open yet and sent them
about the places not explored. The last door is shut by a trap: walking
into the room before it shuts its doors, and a switch set in the room's
wall opens them again, and the last door with them.

O, finding the way out shut behind a door only a switch opens, now says
"The way out is behind a locked door. Its switch is so many meters away"
and O again leads to that switch: of such doors the one nearest the way
out, not one whose switch has been pressed already.

A switch set in a wall is led to on the side it is pressed from: O had
led to the corridor behind the room's wall, where F did nothing. And a
door out of sight is taken as last seen, or open if the map starts it
open: the way had taken the trap room's open doors for shut, and found
no way into it.

### 0139 The way out at the start of a level

A check of all 26 levels, O pressed for the way out where each begins:

0138 led to a switch near the way out wherever the way out was shut, and
at the start of the first level that was a switch 128 meters off, at the
far end of a level not yet explored; five levels began so. A switch is
now led to only once it has been come across, as T has it; until then O
goes on to the places not explored, as before.

On three big levels the search for the way gave up before it knew the
way out was shut, and O said "No way found from here yet. O tries
again" each time it was pressed, and never went on. The way out not
found in time is now taken as not open yet: on to the places not
explored.

### 0140 Starts closed in: a grate to break, a truck's tailgate

The base exit level begins in an air duct with a metal grate across it,
and O found no way and went on to rooms it could not reach. Where there
is nowhere new to go and something to break is close by and in sight,
O now says "No way on from here but through something to break", how
far and where, and O again leads to it.

The rocket level begins in the back of a truck, its tailgate opened by
an invisible trigger reaching under the truck's bed. F looked for its
middle, below the floor, and said "Nothing to use within 15 meters". A
trigger whose middle is out of sight is now looked for at its part
nearest the eye, and F finds it: "Door, ahead, 4 meters". Getting near
enough to use it is not yet worked out.

### 0141 Shut in by the trap room

The trap room of the first catacomb level shuts its doors, and the last
door with them, when walked into. The tester, past the zombies, came to
the last door shut and heard no way round: O took it for a door F opens
- the game says so of it - and F at it did nothing; and O did not offer
the switch, not yet come across.

A door the map gives the locked crosshair is now taken as locked: F
does not open it, only what it is wired to. Only this level's four trap
doors have it. And the switch that opens the way out is offered when it
is within 30 meters, come across or not: from the shut last door, "The
way out is behind a locked door. Its switch is 22 meters away", and O
again leads to the room's switch.

### 0142 Shut in a room by a door a switch close by opens

The tester found the first catacomb level's secret room, its door shut
behind them, and O said everything was explored; the button that opens
the door from inside is in the room, two meters off. When the way out
is not open, O now looks first for a door close by, shut, that a
switch close by opens - within 12 meters, its switch within 16 - and
says "Shut in here: the door out opens with a switch", how far and
where; O again leads to it.

And F, at a switch O led to where it is pressed from, turned the player
to that spot on the floor instead of to the switch: the place F turns
to is now the switch itself, the place O leads to where it is pressed
from.

### 0143 The mode's keys in the Accessibility pages

The tester wanted everything the mode adds in its own Accessibility
section of the settings, the game's own pages left as the game has them;
the mode's keys were nowhere in the menus. Three pages are added, KEYS:
GETTING AROUND, KEYS: THINGS AND ENEMIES and KEYS: WHAT YOU ARE TOLD,
each row its key as the game's Controls page has its own: "Health, H".
Enter, then a key, puts it on that key ("bound to H or Q"); Backspace
clears it; Escape leaves it as it was. The mode's commands are added to
the menus' list of commands (ui_shared.c), with the mode's own keys as
their defaults, and the pages to the Accessibility pages Escape steps
back through (ui_main.c).

### 0144 All explored: the switch of a locked door come to

In the second catacomb level the tester had explored every area; O and
X said there was nothing new, and the door on was shut, its switch 44
meters off and seven meters up. When the way out is not open and
nothing is left to explore, O now looks for a door come to and seen
shut that a switch opens, the nearest the player, and says "Everything
open is explored. The way on is a locked door 14 meters from here; its
switch is 44 meters away", and O again leads to where the switch is
pressed from - before the rooms with things not found.

### 0145 The lock on a slower computer, and a U lock that keeps the aim

The tester heard "Locked" and their shots went wide. The lock turns
with the game's own turn keys, held a frame at a time, and fast while
far off. Below about 47 frames a second a fast frame turned further
than the lock let go at, so the keys stopped while it stayed fast: it
stood 12 to 23 degrees off the enemy. It is fast now only while a whole
fast frame falls short of the point. And the last degrees are a nudge
measured to the degree: a press and a release a few milliseconds apart,
which the engine counts as exactly that much turn (IN_KeyUp). At 25, 30
and 60 frames a second the lock now settles within a tenth of a degree.

And the lock the player presses U for turns them as a sighted player
already looking at the enemy with the mouse: while it is on, the game
is told (+wbutton6, WBUTTON_STEADYAIM), and its turn does not widen the
aim's spread (bg_pmove.c). The tester is attacked the moment enemies
come, and cannot wait for the aim to settle. The lock by itself, and
the player's own turns, count as the game has them.

### 0146 The lock leads a moving enemy

The tester still missed at ten metres. The lock aimed where the game
last showed the enemy, a snapshot and more behind where the server has
them when the shot is fired: measured on the server, the view was a
third of a metre behind a zombie coming on, eight metres off. The lock
now aims a tenth of a second ahead along the enemy's movement, as a
sighted player leads a running man: measured again, 0.4 units off at
ten and a half metres, 2.4 at fourteen, and the shots hit.

### 0147 Traps: the saws, the swinging blade, and the pressure plates

The second catacomb level has a room of three saws, set going by
pressure plates in the floor, and a corridor with a swinging blade. The
tester asked which saw is which, and when it is safe. T listed the
plates as switches ("F uses it"), and O walked over them.

A plate - a button the map sets off at a touch (func_button's TOUCH,
spawnflag 8) - is no longer a switch: it is off T. Coming toward one,
the nearest is said with the wall that clears it: "Pressure plate ahead
right: it sets off a trap. Keep to the north wall, on your left". The
wall is found once, from the map: the side of the narrow way whose wall
a body walking against it clears the plate by. In the saw room that is
the north wall for the first two plates and the south wall for the
last. O's way goes round the plates too, between them where a body
fits, its steps moved a little near a plate to land in the narrow
strips beside them.

A trap - a script mover the map names a saw, blade, spike, axe,
crusher or pendulum - is grouped with the others of its kind near it.
Coming near: "Trap ahead: 3 saws, at rest. Saw 1, right wall, ahead
right, 6 meters. Saw 2, ceiling, ahead, 7 meters. Saw 3, left wall,
ahead left, 10 meters", the numbers kept from then on. The three saws
are not one after another: a plate sets all three going at once across
the same stretch, from either wall and the ceiling, so each is told by
where it comes from. Then, while near: "Saws moving", and when they are
back, "Saws stopped, safe to cross". The blade: "Blade swinging"; after
its swing it hangs low across the corridor, "Blade stopped in the way:
wait"; and once drawn back up, "Blade back up, safe to cross" - a blade
drawn back slowly does not cut, so only a fast move counts as moving.
Crossed on that word, without god mode, the test player came through
whole.

### 0148 The way goes round furniture, and points only where a body fits

One of the test walks on the tram level failed every time, and had been
put down to bad luck. It was not: the walk began inside a chair. A chair
is no part of the map's walls - the game sends it as a solid box of its
own - so the way ran straight through it, and from there every step was
blocked while O kept saying "Facing the way".

The way now goes round anything solid the game sends with a box of its
own and that stands still - chairs and the like, not people - by its
outline and a body's half width, as it goes round a pressure plate; a
step that starts inside such an outline may leave it. And the point O
turns the player toward, the furthest one along the way in a straight
line, must have room for the player's full width and standing height
all the way: the probe that finds the way is narrower than a player, so
that doorways are found, but the player walks the line with their body.

The test walk now starts beside the chair, not in it, and the other
walk thought unlucky - it began half inside a wall and a step - starts
clear of them. And the walk test now tries a step each way from its
start first, and says "START STUCK" at once when the player cannot move
at all, so a bad start is never again taken for bad luck.

### 0149 Walls that close on the player

In the second catacomb level the button at the east end of the
crossroads sets two walls sliding in from either side, over the place
the player stands to press it. The tester pressed it and was crushed;
nothing had said so. Tested: pressed and stood still, the player dies;
running straight back within about 0.8 seconds of pressing, they live;
at 1.2 seconds they do not.

What a switch sets going is in the level's own scripts, so it is read
from them: the switch fires a script trigger; the player's AI script
(maps/<level>.ai) answers it by setting script movers going; each
mover's script (maps/<level>.script) sends it to path corners. A mover
as tall as a body, that comes from somewhere clear of the place the
switch is pressed from and ends over it, makes the switch a crusher.
Across all the levels, that is this one button; its own moving part,
the other two buttons' parts, and a table tipped over in another level
are not. T and F say it before it is pressed: "Button: a trap, walls
close on you. Press, then run back".

And the moment any mover - not a door, which opens again on whoever is
in its way, not what the player rides, not the saws and blade - starts
a move that ends over the player, the shortest way out of every closing
mover's path is said, the way first: "Run behind, 5 meters! Walls
closing". Eight ways round are tried, each to a place clear of the
movers' ends, with nothing in the way and floor under it. For two and
a half seconds nothing else is said over it (ETA_Speech_HoldForUrgent):
on the Mac each line cuts off the one before, and a "Done" that came
next had cut it off.

The same level's three hidden buttons open two hidden doors upstairs
only when pressed south, east, west. That order is in the scripts too:
each button's event sets off one event of a counting entity, which goes
on only when its count stands at that button's place ("accum 0
abort_if_not_equal 1", then "accum 0 inc 1"); the pillar's count, which
every button only adds to, gives each the same place and is no order.
T and F give each its place, "Button 2 of 3", and coming up to one says
it all once: "This button is 2 of 3, pressed in order: first the south
one, then this one, the east one, last the west one. In that order they
open hidden doors. Walls close on you here when it is pressed: press
it, then run straight back at once." The ways are from the middle of
the three; "hidden doors" when what the last sets off is, through
relays, doors.

### 0150 The lift, its bridge, and a door only a switch opens

The second catacomb level's last puzzle: once the three buttons are
pressed, the stone pillar in the middle of the crossroads sinks level
with the floor; stood on, it lifts the player to the floor above, and a
bridge slides out slowly to the north. Across it a switch opens the
door on the south side of the upper floor, reached round a walkway at
the side of the shaft (a jump from the pillar across the gap also
lands there; tested). Nothing said any of it, and at that door the
crosshair said "Door, F opens it": F does nothing at a door switches are
aimed at (the game locks it to the player, KEY_LOCKED_TARGET).

Read from the scripts as the crushers are: a trigger for the player
whose event sends a script mover up well past it is a lift; a door its
event sets off, through relays, is its bridge. Said, tested in the
level: "A lift has come down level with the floor, ahead, 6 meters:
stand on it, and it lifts you up. O leads there" (O is set to it);
"Going up. A bridge comes out as you rise: wait for it"; "Bridge
sliding out, ahead: wait for it"; "At the top" (once it has stood still
a second: its moves run on one from another); "Bridge out, ahead: cross
now"; "Bridge pulling back". The door says "Door: a switch opens it,
not F". And a trap on another floor - the blade below the corridor
upstairs - is not announced.

### 0151 Pressing the buttons in order, with O leading

The tester pressed the crypt's three buttons out of order, found that a
pressed button did nothing pressed again, and did not know how to start
over; "2 of 3" did not say which side each was. Each switch of an order
now has its side in its name ("Button 2 of 3, east"), from the middle
of the three, and its own moving part - the mover its event sends a
little way, read from the scripts - shows whether it is pressed,
whenever the server sends it, a loaded game included.

After each press: "1 of 3 pressed. Next, the east one, 33 meters. O
leads there", and O is set to it. Out of order: "Out of order: the
hidden doors won't open this time. It still counts: 1 of 3 pressed.
Press the rest, and the pillar still comes down. To try the order
again, ride the pillar once: the buttons reset when it comes back
down." The last: "All 3 pressed, in order" (or "but not in order: the
hidden doors stay shut this time"). Coming to one that is not next:
"Button 2 of 3, east. Not this one yet: first the south one, 32
meters. O leads there"; to one pressed already: "...pressed already: it
counts once. 1 of 3 pressed. Next, ...". When the lift is back where it
stood, or a part is seen back: "The buttons have reset: press all 3
again, in order. First the south one, 25 meters. O leads there"; parts
sliding back after that are not taken for presses. A message due while
the crushing walls' warning is heard out waits for it to end. Tested
from the tester's own saved game, in order, out of order, through a
ride and a reset.

### 0152 T lists a puzzle's buttons together

T lists what is left in the area the player is in, so in the crypt's
east room it gave one button of the three: "1 of 1, Button 2 of 3". The
tester asked for the puzzle's buttons together. When any switch of an
order is in the area or in sight, T now lists every switch of that
order, first and in its order, wherever each one is - only the buttons: the
tester did not want it called a puzzle. Each says how it stands, from the
order's own record, which knows of resets: "next to press", "not yet:
the south one first", or "pressed already" - and close by, "Pressing it
again does nothing: it counts once", or for one out of turn, "Pressed
now, it counts, but out of order". Away from the puzzle, T is as before.

### 0153 Where a trap kills: stop before it, out of it, and how far across

The tester was killed by the crypt's blade going for the button past
it. The blade kills along six metres of its corridor, at a blow, while
it swings; the mod said when it swung, not where that began. A trap's
reach is now the map's hurt triggers near its movers, in one box. While
the trap is not at rest: walking toward that box, within four metres,
"Stop! The blade's reach starts 4 meters ahead"; inside it, at once and
heard out like the walls' warning, the shortest way out, of eight ways
round, with nothing in the way: "Out! Run behind, 2 meters". Near it,
the swing is said with what to do, "Blade swinging: wait here, cross
when it is back up", and the safe moment with how far to run, "Blade
back up: run across now, 11 meters". Tested from the tester's own
saved game, without god mode, doing what is said: stopped at the first
word, crossed on "back up", pressed the button, and came back across
the same way, unhurt.

And O, leading to the south button, said "Marker reached" three metres
from it - its usual arrival - which is just inside the blade's reach:
the tester stopped there, pressed, and the next swing killed them. O
no longer arrives while the player stands where a trap kills; it leads
on, and arrived at the button two and a half metres from the wall,
clear of the reach. Stopped inside the reach while the trap is at rest
- its first blow comes in a fraction of a second when it next starts,
too soon for "Out!" - is said too: "Don't stop here: you're in the
blade's reach. Ahead, 2 meters, out of it".

### 0154 Clear of the blade at the button, and T's "F uses it" only in reach

The tester was still killed at the crypt's south button. T said "F uses
it" at four metres - F reaches two and a half - and four metres from
that button is inside the blade's reach; and the blade's own body,
swinging, kills what it touches (a blocked script mover kills,
script_mover_blocked), a little past its hurt triggers. T now says "Walk
2 meters closer, then F uses it" until F reaches; and the reach is taken
a metre wider for staying out of it - O's arrival, "Don't stop here",
the way out, and how far to run across. Tested from the tester's save:
O said "Marker reached" half a metre from the button; pressed there,
the player stood through the blade's swings unhurt.

### 0155 Through the blade without stopping

The tester still died at the crypt's south button. Played from their
own save with enemies on, following O, the test player stopped in the
blade's reach each time O turned it to the way ("Facing the way ... 4
meters"); the safe moment ran out, and "Out! Run behind, 3 meters" sent
it back into the blade with the button as near ahead. And standing at
the button, "Stop! The blade's reach starts 1 meter ahead" was said
over and over - the reach was behind.

Now: O, pressed inside a trap's reach, does not stop to face the way:
"Keep running straight ahead, 3 meters, out of the blade's reach". The
way out takes the way faced, then a little either side, and the way
O leads, over a way back no more than a metre shorter. "Stop!" is said
only walking toward the reach, with where it is: "Stop! The blade's
reach is ahead, 4 meters". The safe moment says how: "Blade back up:
run across now, without stopping, 11 meters". The extra metre for the
blade's body is for swinging blades only: at the west button "Don't
stop here: you're in the saws' reach" was said, and the saws do not
reach there. Played twice from the tester's save, enemies on, doing as
said - W held through on "without stopping": the button reached and
pressed, unhurt.

### 0156 Cross for me

The tester still could not get past the crypt's blade to the south
button: judging its safe moment and running dead straight through take
eyes. They asked for a key that does that much, the game's design kept:
the blade, its timing and its danger as they are. Slash (free in the
stock config, where every letter is taken; on the Keys: Getting around
page as "Cross a trap for me"), near a trap whose reach is known - the
blade, the saws - says "Crossing. Waiting for the blade: stay still. Any
move of yours stops it"; waits for the trap to come back to rest from a
move, so the whole safe moment is the run's; says "Now", turns the
player along the narrow way through the reach and runs them straight
across - to what O leads to, if it lies just beyond, a body's width
short, else past the far side - and stops: "Across. Button 1 of 3,
south, ahead: F uses it". F is still the player's. A move of their own
(back, aside, a jump, or forward while waiting) stops it: "Crossing
stopped"; so does being held up. Tested from the tester's own save,
without god mode: across, the button pressed with F, and back across,
unhurt. And a switch of an order pressed already says so when F or T
names it: "Button 3 of 3, west, pressed already".

### 0157 Buttons heard out; zombie warriors warned of

In the crypt's blade corridor the tester heard no buttons on T. They
were on the list, but the first line began "No things left in this
area", and the blade's "swinging" and "back up", every few seconds, cut
the rest off on the Mac before a button was named. Now "No things left"
is not said when the list goes on; and while T's answer is heard, a
trap's coming and going waits - unless the player is in its reach or
walking into it - and is said once the answer is over, as it stands
then; what the cross key goes by is not held back. The puzzle's buttons
are listed too anywhere near them on their floor, once come across,
while any is still to press: past the crossroads' north door T said
"Everything found has been taken or used". And a zombie warrior - the
crypt's come out at the crossroads, and swing blades - is said once,
the first time one is within 25 metres on the player's floor, seen or
not: "Zombie warrior with a blade, ahead left, 14 meters. U locks on to
it". Tested from the tester's save: all three buttons heard in the
corridor, the blade's line after them.

### 0158 The crypt to its end

The rest of the crypt walked from the tester's save, and what was found
on the way. The script brings the pillar down after any three presses,
in any order; the order - south, east, west - only opens the hidden
doors. The buttons' lines said otherwise: "press all 3 again, in order",
"not yet: the south one first". They now say any order brings the
pillar, and the order is for the hidden doors. After every ride the
bridge pulls back and the pillar sinks, resetting the buttons - the
tester found them reset and did not know why. The bridge now says how
long it stays, read from the level's script: "Bridge out, ahead: cross
now. It pulls back in 9 seconds"; still on the lift as it goes, "You're
still on the lift: it goes back down"; across, "Behind you, the pillar
has sunk back, and its buttons have reset: you don't need them again",
and T no longer lists them once you have stood above them. The pillar
was taken for closing walls as it rose - "Walls closing" talked over
"Going up": lifts and their bridges are not walls now. At the east
button, running back on from the walls slides into a spike pit with
slippery edges: the warning says where to stop, from the floor ahead:
"Run behind, 4 meters, and stop: a drop 3 meters past that! Walls
closing"; and walls held up and retrying say it once. The treasure
lies where spikes come up the moment it is taken: T says "Treasure,
spikes come up under it when it is taken... Walk up to it, and the
moment you have it, step straight back" - so taken, unhurt. Spikes that
come up and stay were "stopped: run across now"; now "Spikes up, and
they stay up: keep off them". A zombie warrior is warned of once it is
free - in sight, or on the move - not sealed behind a wall. And the
floor moving under the player is said: "The floor under you is cracking
and tilting: it is giving way", "The floor is falling, and you with
it" - the crypt's end, into the room the way out is from.
The floor drops the player in the room before the way out, behind a
door the way finding does not go through, and O said "The way out is
not open yet": now "The way out is past a door, 2 meters. Turning you to
it: F opens it, then walk straight on through" - and through it, the
level's end. And O on a thing it cannot reach, asked again from the same
spot, goes on to the way out instead of "no way" again and again: after
the fall, it was still on the treasure left above.

### 0159 The blade's safe moment

The tester still died going for the crypt's south button, the cross key
getting them there "by luck". The level's script says why: the blade,
drawn back up, waits 0.5, 1.5, 2.25 or 5 seconds at random before it
swings - the half by the button first - and across from the top of the
corridor is two seconds and more. "Back up: run across now" was a
gamble, lost one time in two. Now the slow draw back is watched, and
the go is 0.8 seconds after it ends: not swung by then, the wait is a
long one. The cross key walks the player up to the edge of the reach
first ("Walking you up to the edge of the blade's reach, 5 meters, then
waiting there for the safe moment"), faces across, and at the go runs at
a sprint. By hand, from the edge: "Now: run across, without stopping,
10 meters"; farther: "Blade back up. Too far to get across in time from
here: walk 4 meters closer, to the edge of its reach, and wait there. Or
slash crosses for you". Tested from the tester's save without god mode:
six crossings and two round trips, button pressed, all alive. A
button's own part pressed in is no longer "Walls closing"; and "Stop!"
is not said while the cross key moves the player.

### 0160 Buttons after a load

Back from dying, the tester was told the crypt's puzzle had to be done
from the beginning - after a save as much as before one. The game keeps
which buttons are pressed in its saves; the mode knows only what it has
seen of them, and kept what it saw before the load: a button pressed
after the save was taken for pressed, then seen not, and "the buttons
have reset: press all 3 again" was said. Now a load forgets what was
seen of the buttons, the lifts and the traps, without a word, and each
is learnt again as it is seen: until then T says "not checked since the
game was loaded", and seen, "pressed already" or not, as the game has
it. A button learnt to be pressed is no longer "Done. Nothing else
found", and the button's state is short enough not to be cut off: "any
order; in order, the south one first".

### 0161 Round the plates

The crypt's west button lies past three saws that cut only when a plate
on the floor sets them off - one plate by the north wall, one by the
south, one in the middle. Told the wall to keep to plate by plate, the
test player following O drifted onto one, and the saws cut it down, as
they had the tester. The cross key now takes the saws too: it finds a
way that touches no plate - the floor on a grid, each plate and a body's
width round it kept off, the walls too - and walks it, stopping at each
turn to face the next: "Now. Walking you round the plates: 5 turns", and
"Across, no plate touched. Button 3 of 3, west, ahead: F uses it". There
and back from the tester's save without god mode, the saws never
started. While it walks, the plate tips and "Don't stop here" are not
said. And a plate stepped on is no longer "The floor is falling".

### 0162 The next button, after a load

After a load, a button not seen since may be pressed already: the
tester was sent on to the crypt's south button, and found it pressed.
The next to press is now one known not to be pressed, if there is one;
only then one not checked, said so: "the south one, 30 meters, not
checked since the game was loaded: it may be pressed already". A press
counts those checked: "1 of 3 pressed, of those checked since the game
was loaded; 1 not checked yet. Next, the west one" - and is not taken
for out of order while some are not known.

### 0163 Quiet at the button past the blade

Arriving at the crypt's south button off the cross key, the tester heard
"Out! Run ahead, 1 meter" - the blade starting its swing while they were
still in the metre kept round its reach, already running out of it -
and, standing there, was never hurt. "Out!" is no longer said to someone
in that margin already leaving it at a run; in the reach itself, or
standing in the margin, it is. And "Now: run across" is said only facing
the blade: at the button, facing the button, it came every swing.
Three crossings from the tester's save without god mode: across, the
button pressed, nothing but what was needed said.

### 0164 A save loaded from the menu

From the tester's save, by the west button, the south one was "next to
press", and pressing the west one, "2 of 3 pressed. Next, the south
one" - as the pillar came down: the game had all three pressed. The
south button's part is out of what the server sends from there, and a
save loaded from the menu was taken for a level begun afresh, where
nothing is pressed. Now a loaded game is known by the save's name the
game keeps while one is played on: the south one is "not checked since
the game was loaded", the west one "next to press", and the press
counts those checked. The pillar coming down marks all three pressed.
And slash at the saws' far end went back across them, away from the
button: it now goes the way O leads, or, in the trap's reach already,
the way faced - from the tester's save, round no plate, to the button.

### 0165 F out of reach says so

F three metres from the crypt's west button turned to it and named it -
"Button 3 of 3, west, ahead, 3 meters" - and pressed nothing: F reaches
two and a half. The tester heard no press, and did not know why. Out of
reach, F now says so and what to do: "Too far to reach from here: walk
1 meter closer, and I say when F reaches it"; walking on, "Button 3 of
3, west, in reach, F to use". From the tester's save, so: the button
pressed, and the pillar down.

### 0166 The pillar tells

From the tester's save the south and east buttons were pressed, and the
west one brought the pillar down - but the mode, not having seen the
south one since the save was loaded, said "Next, the south one... O
leads there": O was taken off the pillar, and the tester took it that
the puzzle was to do again. A press that may be the last now says so and
leaves O alone: "2 of 3 pressed, of those checked since the game was
loaded. If the south one was pressed before the save, the pillar comes
down now: listen for it". The pillar coming down is said, and O leads
to it; only if it has not come down six seconds on is the next button
named. With all of them pressed, T lists them no more, and with nothing
left, says the lift: "Nothing left to take or use here. The lift is
down, behind left, 25 meters: stand on it to go up. O leads there".

### 0167 A save loaded again

The tester pressed the crypt's west button, the pillar came down - and
on the way back to it, through the saws, a plate was stepped on and the
saws killed them. The game loads the last save at once, and says
nothing: the pillar was up again, the west button out, and the mode -
not told of the load: the level's clock and start stay, and health is
as saved - said "the pillar has sunk back, and the buttons have reset".
The tester took the level, or the mode, to be broken. The buttons and
the pillar go back by themselves only after the pillar has been ridden
up; going back without that, the mode now takes it for a save loaded
again: "The last save is loaded again: what you did since it is
undone", and what was seen is forgotten and learnt again. Ridden and the
bridge missed, the reset is said as before. And the saws now say what
gets past them: "Plates on the floor set them off: slash walks you round
them, touching none", and at a plate, "Or slash walks you round".

### 0168 Wider round the plates; the bridge on O

Crossing the crypt's saws back from the west button with slash, the
first plate went down - "Across, no plate touched" said all the same -
and the saws ran: likely how the tester was killed, and the save loaded
again. A body is 36 wide here, not 32, and a plate goes down a touch
before it is reached; the way round kept 22 off, aimed once at each
turn and let drift. Now it keeps as far off as the way allows - 30, 26,
24, then 22 by the middle plate, where a hand's width lies between it
and the wall - with the body's true width against the walls, and is
steered on each turn all the way. Both ways, twice each, no plate went
down. And the bridge is on O: "Bridge out, ahead: cross now. It pulls
back in 9 seconds. O turns you to it" - O then faces its far end:
"Facing the bridge: walk straight on, 5 meters, to its far end", and
"Marker reached" across it.

### 0169 Listen for the pillar

After the west button, the tester heard "2 of 3 pressed, of those
checked since the game was loaded. If the south one was pressed before
the save, the pillar comes down now: listen for it" - and took it, with
its loading and its save, for a game loaded again. A press that may be
the last now says only "Pressed. Listen for the pillar coming down";
the pillar says itself, or, not down six seconds on, the button still
to press is named. Tested loading the save as the tester does, from the
start: no word of a load.

### 0170 Off the bridge

The tester crossed the crypt's bridge and was back among the buttons:
O's "Marker reached, the far end of the bridge" came three metres short
of where it was set - on the bridge itself - and, stopped there, the
bridge pulled back into the wall from under them, and they fell to the
floor below, the pillar reset. The far end O turns to is now set well
past the bridge, so "reached" comes on the ledge; stepping off it is
said - "Across: you're off the bridge. T finds what is next" - and the
bridge pulling back with the player still on it is urgent: "Off the
bridge! Walk on, 2 meters". Tested walking across, and stopping
halfway: both on the ledge.

### 0171 No way found

"Finding the way. A moment" - and the tester: the moment is not time
enough. O waited eight seconds for the way, and then said only "No way
found from here yet. O tries again". It now waits four; and with no way
found to something near, turns the player straight toward it and says
how far and how high - "8 meters above you" says it is another floor -
and that X lists the ways out and T what is left; to something far, the
same, without the turn.

### 0172 Stand still on the lift

The tester rode the crypt's pillar up, did not know how long to wait,
walked about on its small top and fell off it - and the bridge came out
above, out of reach. Rising, every metre was "Ledge ahead, 1 metre
down... 7 metres down", heard as a call to move. Now, stepping on:
"Going up. Stand still on it: the bridge is out in about 14 seconds" -
the time read from the bridge's own move, said once; at the top: "At
the top. Stand still: the bridge is out in 5 seconds". The ledge lines
are quiet on a lift, and its edge is a stop W again does not take the
player over: "Edge of the lift: stay on it, and wait for the bridge".
Tested walking about at the top: stopped at the edge, then across.

### 0173 The lift on F1, X and T

On the crypt's pillar the tester pressed F1 and was not told they were
on it; X and T did not name the pillar; past the bridge, T did not list
the north switch until it had been seen. Now F1 says the lift first, and
X on it says only the lift: "On the lift, going up: stand still. The
bridge is out in about 11 seconds"; "On the lift, at the top. The bridge
is out, ahead right: O turns you to it, then walk across". Down and
waiting, T says it: "The lift is down, behind left, 25 meters: stand on
it to go up. O leads there". And a switch in the area the player is in,
on their floor, is on T before it has been seen - past the bridge,
"Button for a door, ahead right, 9 meters. O leads there".

### 0174 The lift on X; O on the lift is the bridge

The tester asked for the lift on X once it is down, and on the pillar
heard O say there was no way further - O still on something chosen
before, which the pillar's top has no way to. X near the lift down now
says it first: "The lift is down, ahead, 2 meters: stand on it to go
up. O leads there. X again lists the ways out"; X again, the ways as
ever. And on a lift with a bridge, O is the bridge, whatever was chosen
before: before it is out, "On the lift: stand still. The bridge is out
in 4 seconds"; out, "Facing the bridge: walk straight on, 8 meters, to
its far end". Tested with a waypoint chosen beforehand: across.

### 0175 Locked when on target

The tester fired the Mauser the moment they heard "Locked", scope or
none, and missed far zombies again and again. "Locked" was said as the
enemy was taken, before the turn to them: tested, the sights were then
44 degrees off - a miss at any range but point blank. Now "Locked" waits
till the sights are on the enemy and the game's spread lets the shot hit
at their distance (the server's own figure: the client keeps none);
tested, said 0.14 seconds later, 6 cm off, and the shot fired on it
killed the soldier. A scope just raised starts at its least steady and
takes up to 13 seconds to settle; past about 20 metres that is said:
"Locked, Zombie, ahead, 25 meters. Hold still: your aim steadies in 9
seconds, or half that crouched", and "Steady" when it is. Said by 2
seconds whatever, so the key is never silent.

### 0176 Up on the crates

In the church the tester found a large health pack by some crates and
could not take it. Read from the map, one lies on top of a stack of
crates, three metres up - a pallet, crates on it, and one more on top -
and T said "Large Health, ahead, 3 meters. Walk onto it"; a waypoint on
it said "Marker reached" at the foot of the stack, its distance counted
in whole metres coming to three. Now T says it: "Large Health, ahead, 4
meters, on top of something, 3 meters up. Climb up to it: O leads the
way, a jump at a time"; and a marker that is a place to stand - ground
under it - is not reached from more than a jump above or below it. A
switch on a wall, reached by F from the floor, is as before.

### 0177 Onto the health

The health pack the tester could not take, with 36 health, was the one
on the floor in the church's south-west corner, in a gap between a
crate and the wall. Chosen with T and led to by O, it was "Marker
reached" three metres short of it, the crate's corner between; walking
on from there, "ahead left", went into the crate. A thing taken by
walking onto it - health, ammo, a weapon, treasure - is now reached
standing on it: O's way leads right onto it, and "Marker reached" is
said only there. Tested from two starts by the crate: reached 1 metre
off, on it, both times.

### 0178 Keys gone, enemies heard

The tester finished the crypt without the cross key, and asked for it
gone, and found M, the enemy callouts off and on, of no use. Both keys
are given up - let go of once where they are still on the mode's
command, and off the Accessibility pages - and the callouts are put
back on for a player who had turned them off; the trap lines no longer
name slash. The cross key's walking is left in the code, unbound.

They also found the callouts came too late: a sighted player sees an
enemy coming sooner, and is shooting by then. An enemy coming at the
player out of sight - within 25 metres, near their floor, moving toward
them - is now said as one in sight is, and kept while within 32 metres.
The server sends a character's movement extrapolated (TR_LINEAR_STOP),
not interpolated, which the aim's lead had been waiting for in vain.
Tested at the crypt's start with the enemies hunting: "Enemy Zombie,
ahead left, 23 meters", out of sight, where nothing was said before.

### 0179 Crouch stays

The tester pressed C to crouch and stood up the moment they let go: C
was back on the game's own crouch, which lasts only while the key is
held - the game's defaults (default.cfg) put it there, and the mode
moved C to its own crouch only once. Wherever C is on +movedown it is
now moved to the mode's crouch, C and C again, every time the game
starts. And the crouch is let go of only at death or a cutscene, not
for a moment the game holds the player still. Tested with C put back
on +movedown before the start: pressed and let go, "Crouched", and
still down after walking on.

### 0180 Ghosts thrown

The tester found zombies, and Helga at the end of the crypt, throwing
ghosts at them. A zombie stands and draws the light in for up to six
seconds (AIFunc_ZombieAttack2), the ghosts flying at its enemy as it
goes; a sighted player sees the glow gather. The attack lasts only
while it sees its enemy. Now, as one begins at the player: "Zombie
throwing ghosts at you, ahead, 12 meters: get out of its sight". Once
for each attack, and not for one at someone else: tested at the
crypt's start with the enemies hunting, the zombie's first attack, at
the soldier it was fighting, went unsaid, and its next two, at the
player, were said.

### 0181 Crouch as a setting

The tester wanted the game's own controls kept as they were, and the
crouch that stays down as an Accessibility setting instead. C is the
game's crouch again (+movedown): moved back once where it was on the
mode's, and no longer moved to it at every start as in 0179. The new
setting, Moving and aiming, "Crouch key: press to crouch, again to
stand" (eta_crouchToggle, on), makes the crouch key - whichever key the
player's Controls put it on - crouch on one press and stand on the
next: in the engine, a real key's press holds a made-up key in the
button until the next press, and its release does nothing; the mode's
own crouches, on made-up keys, hold only while held. The cgame lets it
go at death or a cutscene. "Too low to stand here" now follows the
player's command, whatever held the crouch. Tested: C tapped, crouched
through a walk, tapped, standing; with the setting off, down only
while held.

### 0182 O after a switch

In the church, after the first switch, O said there was no way on. Two
things O kept from before the switch. A door out of sight was taken as
it was last seen, though the game already told the client each door's
lock: a door open now was 'd', the same as one shut that opens by hand,
so the open one stayed shut. The game now says 'O' for a door open now,
seen or not, and out of sight the client takes doors as the game says.
And the places O marked blocked - "Blocked. Finding a way round", the
player held against the church's portcullis while it was down - stayed
blocked after it rose; and what O had found no way to stayed so for
three minutes. Now, when a door opens or shuts anywhere, a gate the
script moves starts or stops where it is seen (not the traps), or the
player uses something, those are forgotten and the way looked for
afresh. Tested at the first portcullis: held against it, the switch
pressed, and once it had risen - thirteen seconds - O led through it,
"Marker reached" on the far side.

### 0183 On toward the objective

In the church, with one objective of three met, the tester heard O say
there was nowhere left to explore, and asked to be led on toward the
objectives, as a player keen to get on follows the way the level opens,
without the story given away. Each "objectivemet" line of a level's
scripts is now followed back, as a door's unlocking is, to where the
player sets it going: a place walked into, something to break, a
switch. With nothing open left to explore and the way out still shut,
O leads to the nearest such place for an objective not met yet:
"Everything open is explored. On toward your next objective: <the
notebook's words>, 25 meters, ahead right. O again leads there". Only
where - T says what is there once it is come to. Found in the church:
the thing to break that unlocks the way to the cathedral, for "Pursue
Helga von Bulow"; an objective met by beating soldiers has no place,
and O goes on as before. Tested by reading the places out in three
levels; not yet walked with everything explored.

### 0184 The notebook says done

The tester asked for the notebook to say which objectives are met,
rather than a key of their own. The game's notebook is the mission's
briefing, objectives and all, with nothing to show which are met. Read
aloud, it now says ", done" after each one met, and ends each objective
with a full stop - the page ran one into the next, heard as one
sentence. The objectives' words come from the cgame, which reads them
from the same pages, as eta_objectiveText1 on; each met one's
g_objective cvar is 1. Tested in the church with the second met:
"MISSION OBJECTIVES: Infiltrate Wulfburg Church. Pursue Helga von
Bulow to the ruined cathedral, done. Eliminate all of von Bulow's
personal "Elite guards"."

### 0185 F2 gone

With the notebook saying which objectives are done, the tester asked
for F2, the objectives key, gone. It is let go of once where it is
still on the mode's command, and taken off the Accessibility pages and
the install notes; the command stays, for a player who binds it.
Tested: after a start, F2 bound to nothing.

### 0186 The church: who is there, first

In the church's opening scene the tester heard the place, then the talk,
and only at the end who was talking: the people were described in the
last shot, after it all. Watched again, shot by shot (eta_cameraShots),
Helga speaks about seven seconds in, as the camera comes down to the
tomb. The first line now says who is there before she does: "A tall
stone church. Below, by a tomb: Helga von Bulow, stout, in a white shirt
and black tie; an old scientist in glasses; a red-haired woman in black
leather". The last shot says only what is new: "A dead warrior lies on
the tomb. The woman in black leather watches, pistol in hand".

### 0187 Helga, heavy

The tester remembers Helga as fat, and "stout" did not say it plainly:
she is "a heavy woman in a white shirt and black tie".

### 0188 Gates and their switches

In the church the tester heard O say it could not find the way out. A
walk test showed why: O's way-finding does not know the portcullis the
script raises, so it planned straight through the shut gate, and O
turned the player again and again to "the opening nearest the way".
The switches that move each gate are now read from the map (six in the
church). When a shut gate with a switch is on the way, or no way is
found and one stands toward the place, O says "A gate is shut across
the way" and leads to its switch, or says it is right there and F
presses it. After F, O says the gate starts a few seconds after the
switch, then "The gate is still moving" while it rises, then "The gate
is open. O leads on", and leads again to where the player was going.
Tested in the church: from seven metres off, O led to the switch, F
raised the gate, and O led through to a place beyond it.

### 0189 Enemies described, Elite guards named

The tester had never heard how the enemies look, and asked who the
woman talking to the soldiers before the dig site was: an Elite guard
(the game's own sound files for her lines are named "eli"). The
cutscene lines now name the women in black leather as Elite guards, in
the church and in Unhallowed Ground. And a couple of seconds after the
first enemy of a kind is in sight, one sentence says how that kind
looks - soldiers, Elite guards, Black guards, Venom soldiers, zombies,
zombie warriors, Lopers, stim, proto and super soldiers, frogmen -
once ever, remembered across missions in eta_enemiesMet. Tested at the
start of the second crypt level: the soldier and the zombie warrior
were each described once, after their own line.

### 0190 The church's secret: the way up, step by step

The tester found the church's secret area and could not reach it; a
helper's search of the map found no way in, but a walkthrough video the
tester sent ("jump over something, then run over something") showed
there is one. The gallery along the north wall of the nave is reached
from the wooden landing over the hall: onto the landing's low rail, up
onto the top of the wall beside it, and off the wall's end onto the
beam that runs along the north wall into the gallery. A test player
pressing keys made the one long jump once in about twenty-five tries.
Now T names it "Secret area, by a running jump", and O leads to where
the run starts. There the mode turns the player exactly for each step
(held turn keys, then nudges measured to the degree) and makes the
jumps, while they hold W: to the exact start, W let go of early enough
that the slide ends on it; a running jump with Shift and W onto the
rail; a hop onto the wall; a walk off its end onto the beam. W is let
go of for them on landing on the rail or the wall, so it never walks
them off over the drop, and the edge guard keeps watch until the run
starts. Each landing is said, and a fall below says the way up starts
again. Tested in the church from six starting spots on the landing:
the five that ran with Shift held each reached the gallery, and the
game said "You found a secret area"; the one run without Shift fell
short, into the pocket below the beam.

### 0191 The secret's way up: O leads there, and nothing walks you off

The tester, in build 247, could get no closer than five metres to the
church's secret: after the first O said the way up starts from the
wooden landing, every O after it said the same again instead of leading
there. Now the second O leads to the start like any other place. Tests
of a player pressing O and W freely during the steps found two
dangers, both closed: O during the steps led off toward the way out,
and W then walked off the landing - now O during the steps says the
step again, and W while not facing the run is let go of, with the edge
guard on; and a run without Shift, or out of breath, fell short into a
pocket below the beam - now it is not begun, and says why. Tested: the
free presser stayed at the start; done as told, from seven metres
away, twice, each reached the gallery.

### 0192 Places described as they look

On the church's wooden landing J said "the corridor", and the tester,
who fell after reaching the start of the guided way up, asked instead
to be told what is in front of them, as a sighted player sees it, and
to jump by themselves. Places that matter and that an area's name says
nothing of now have words of their own, said once on first standing
there and by J each time: the landing ("high over the main hall... a
drop of 13 meters, which kills, behind a low wooden rail, knee high...
a stone wall about chest high... past its west end, a step lower, a
narrow beam runs west along the north side of the hall into a
gallery"), the rail, the top of the wall, and the beam. The guided
steps stay for whoever wants them. Tested: each said on arriving and by
J at all four.

### 0193 M: what is ahead

The tester asked, beside J's area, for a key that says what is in front
of them, as a sighted player sees it at a glance - whether there is a
platform to get onto. M looks straight ahead along the view, up to 13
meters, and says the first thing that is not open floor: a ledge up and
how high (knee, waist or chest high), whether a hop takes it, how far
its top goes and what is past it; or where the floor ends, how deep the
drop is and whether it is safe, hurts or kills, and floor across the
gap; or a wall; and first, when the player stands on something narrow
or by an edge, which side. M was free since the enemy callouts left
it; it is set only where empty, and is on the Accessibility keys page.
Tested in the church: on the rail facing the wall, "The edge is right
beside you, on your left. A ledge up, knee high, right in front of
you, a hop up. Its top goes on 1 meter"; on the wall top facing west,
"The floor ends right in front of you: a drop of 14 meters, which
kills"; on the landing facing west, "The floor ends 2 meters ahead: a
drop of 13 meters, which kills"; on stairs, "A step up, 1 meter ahead".

### 0194 The rail is not a path

The tester got onto the church's low rail, heard J and T name a
"Breakable wood" nearby, took it for the way to the secret, walked
along the rail toward it, and fell to their death. The two pieces of
wood are parts of the rail that an Elite guard's body breaks, killed
against it, as it falls into the hall (trigger_deathCheck): a scripted
scene, not something for the player. Breakables that a guard's death
check breaks are now off T's list on every level. The rail's own
words now say it is a hand wide, and that only north (the hop up onto
the wall) and east (back onto the landing) are safe; and on it, W
any other way is let go of, with "Stopped: on the rail that way is the
drop" - the edge guard had seen rail ahead and let the walk along it
go. Tested: T on the rail lists only the secret; walking south along
it and south-west were stopped; east stepped down onto the landing.

### 0195 The sprint made for you

The tester, following the steps, fell short every time after "Marker
reached". Here the steps worked at 40, 60, 76 and 125 frames a second,
with the sprint pressed together with W; pressed a moment after W, or
with Shift set to walk, the run is too slow and the jump falls short.
So the mode now holds the sprint for the player through the run, as it
already made the jump: only W is held. The speed at the jump is
checked (352 when it works; at least 330 is asked), and too slow, the
jump is not made, W is let go of, and they are turned back to the
start. "Marker reached" is not said while the steps are under way: the
secret is a few metres from the wall top, and it was said there,
mid-way. Tested from the tester's save with a player that does only
what is said - stand still while turned, then hold W until the next
step is said - at 76 and 60 frames a second and three times more:
each reached the secret gallery.

### 0196 Your turn wins

On top of the wall, four metres from the church's secret, the tester
could not turn: while the steps of the way up ran, the mode turned
them back to the step's heading each time. Now the player turning by
themselves - any turn that is not the mode's own held turn or nudge -
stops the steps at once: "You turned, so the steps are stopped, and
your keys are yours. O starts them again". Tested: a turn of the
player's at the start of the run stopped the steps and the view stayed
where they turned it; the player who does as told still reached the
gallery twice from the tester's save, with no false stop from the
mode's own turning.

### 0197 "Turned. Now hold W"

The tester's turns, on top of the wall, mostly ended facing the east
wall, not the beam: the steps said "stand still while you are turned"
but never when the turn was done, so they turned by themselves
meanwhile, against the mode's turn. The mode's own turn lands right at
20, 30, 60 and 76 frames a second. Now each step says "Turned. Now hold
W" the moment its turn is done (within a degree and a half). Tested
from the tester's save with a player who holds W only after hearing
"Turned", at 76 and 30 frames a second: each reached the secret
gallery.

### 0198 The enemies still alive

The tester had done everything in the church they knew of and still
could not leave: its third objective counts twenty Elite guards dead
(maps/church.script, objective3), the way out works only with all three
objectives, and in their save four Elite guards were still alive in
rooms behind them. The client knows only the enemies in its sight. The
server now sends, every half second, the enemies alive and in the level
now (spawned, not killed; not allies or neutrals), each with its kind
and place (CS_ETA_ENEMIES). U with no enemy in sight says how many are
left and of what kind, and where the nearest is, and chooses it for O:
"No enemy in sight. Still alive in the level: 4 Elite guards. The
nearest, Elite guard, 21 meters, ahead, 12 meters below you. O leads
there". Tested from the tester's save: from the wooden landing U said
so and O led toward the nearest.

### 0199 Found secrets stay found

After emptying the church's secret room the tester still heard it on
T's list. The list is made afresh when a save is loaded, and the mode
knew only which secret was found as it was found, not after a load.
Now when the game's own count says every secret of the level is found,
none is listed. Tested: secret found, saved, loaded - the landing's
area said "No things left here".

### 0200 O on to the enemies left

O, with everything open explored and the way out not open, led to an
objective only where the level's script meets it at a place; the
church's last objective counts the Elite guards killed, and O did not
lead to it. Now, with no objective place left and an objective not
met, O says the next objective in the notebook's words and leads to
the nearest enemy still alive: "Everything open is explored. Your next
objective: Eliminate all of von Bulow's personal Elite guards. Still
alive in the level: 4 Elite guards. The nearest...". U's own answer
with no enemy in sight is unchanged and was tested again; this O path
was not walked end to end in a test, as it needs the whole level
explored first.

### 0201 Olaric

The tester, at the tomb, remembered its boss as Olaric. The game's code
calls him Helga (AICHAR_HELGA, ai_boss_helga "helga_zombie"), after
the woman who raises him; his model is the beast's. The mode said
"Enemy Helga": it now says "Olaric", and the first time he is in sight
says what he is - "Olaric is the ancient dead warrior Helga raised
from the tomb: a huge rotting beast. He throws spirits at you, and
strikes hard up close" (his attacks are AIFunc_Helga_SpiritAttack and
AIFunc_Helga_Melee). The ghost warning already covered him.

### 0202 U turns you toward the enemy out of sight

In the tomb the tester heard Olaric's steps, pressed U and heard there
was no enemy - he was behind a pillar - and could not turn fast enough
by keys to face him as he came out. U with no enemy in sight, the
nearest still alive within 40 meters, now also turns the player toward
it: "No enemy in sight. Still alive in the level: 1 Olaric. The
nearest, Olaric, 28 meters, ahead left. O leads there. Turned toward
it" - and a moment later "Enemy Olaric, ahead, 26 meters". Tested in
the tomb's arena.

### 0203 The waypoint on top on L, the waypoint list on K

In the boss fight the tester found stepping through L's list too slow to
get back to the ammo and health below the arena, and asked for one
waypoint kept on top. Shift+P marks where the player stands as the
waypoint on top, named for the supplies the map lays out within 15
meters ("ammo and health"), or else as P names a waypoint. It is kept
apart from the nine, so P never pushes it out. L now goes straight to
it - how far, which way, how far up or down - and chooses it, so O leads
there; "Back at the waypoint on top" is said on arriving. The list moves
to K, on and round, Shift+K back (accessibilityWaypointList, bind
generation 27, taken over only from K's old step back). The brackets
were tried for the list and given back to the game's weapon steps at the
tester's asking. Spoken hints that named L for the list now name K.
Walked from the boss arena with O to the waypoint on top in the cellar
in 26 seconds.

### 0204 O leads to the boss

In the tomb the tester wanted O on the boss, U on the zombies about them,
and L on the waypoint back to the ammo. While a boss (AICHAR_HELGA, the
tomb's Olaric, or AICHAR_HEINRICH) is alive in the server's list of the
living (CS_ETA_ENEMIES), O with nothing chosen leads to the nearest boss
instead of the way out, and O again moves the marker to where the boss is
now and turns the player toward it. Something chosen - the waypoint on top
with L - still comes first. Tested in the arena: "Olaric, 30 meters, ahead
left", then O again "Facing the way. 18 meters, then left. Olaric, 27
meters", while U locked on to a zombie 7 meters off.

### 0205 Shift+U: the boss, or the enemies and whether they have seen you

U locks on to the nearest enemy, and in the tomb the tester could not pick
Olaric out from the nearer zombies; in the forest they must keep checking
which enemies can see them. Shift+U (U's own command, Shift read with
trap_Key_IsDown): while a boss is alive (CG_AccessibilityBossAlive),
locks on to the boss if in sight, or turns toward the boss out of sight;
with no boss, steps through the enemies in sight as the retired I did,
each said with what the game sends of its alert state (entityState_t
aiState): has not seen you, heard something, alert and searching, or has
seen you. U then locks on to the one chosen. Tested: "Locked, Olaric,
ahead, 23 meters" with zombies nearer; in the forest, "Soldier, 1 of 1,
behind right, 89 meters, 17 meters above you. Alert, searching. U locks
on".

### 0206 The way the player chose keeps O

The tester, going down to the ammo with L and O in the boss fight, was
led to the zombies instead. Two things took O away from the waypoint: O
pressed again on the way led to the boss (0204), and U with no enemy in
sight chose the nearest enemy left for O (0198). CG_AccessibilityLeadBusy
says when O leads, or is about to lead, somewhere the player chose - not
the way out, the boss or the nearest enemy left - and then neither takes
it: O again turns toward the waypoint, and U says the enemies left
without "O leads there". Tested in the arena: L, O, U, U, O, O stayed on
the waypoint on top with Olaric and the zombies about.

### 0207 L leads at once

The tester meant L alone to take them back to the ammo, without O. L now
chooses the waypoint on top and leads there at once, as O does with a
choice (CG_AccessibilityWayOut): "Facing the way. The waypoint on top,
ammo and health, 31 meters, 2 meters below you". L or O again turns
toward it. Tested in the arena with U locked on a zombie between.

### 0208 Fight waypoints forgotten when a game is loaded

The tester, back from dying, still had "where the fight began" waypoints
on K for fights the reload had undone: the cgame lives on through a
load, and so did the waypoints. When a game is loaded (ETA_LoadedForget,
on a new level start time), the waypoints kept by themselves where a
fight began are dropped and the rest renumbered in order; a fight in
progress is forgotten too, so no "Fight over" is said for it. The
player's own waypoints and the waypoint on top stay. Tested: a fight
waypoint and a P waypoint, then dying - only the P one was left, as
waypoint 1.

### 0209 Who has seen you, said by itself

In the forest, where a sounded alarm fails the mission, the tester wanted
most to know which enemies had not seen them yet, without a key. The
callout for an enemy coming into sight now ends with what the game sends
of its alert state (entityState_t aiState): "Enemy Soldier, ahead, 19
meters, has not seen you" - or heard something, alert and searching, has
seen you; several arriving together, "none has seen you" or how many
have. And the moment the first enemy turns to fighting the player after
fifteen calm seconds: "Soldier has seen you, ahead, 19 meters" - only the
first, so a fight already going does not say it of each enemy joining.
Tested in the forest with notarget on, then off.

### 0210 Fights undone on dying or a failed mission; U's list for bosses only

The tester, failed by an alarm in the forest, still had the fight's
waypoint after the load, and found the soldiers still alive somewhere in
the level, said on U, of no use. Dying, or "Mission Failed" on the
screen (the cp missionfail centerprint), now drops the fight waypoints at
once, and no fight is counted - no "Fight over", no waypoint - until the
player lives again or a game is loaded. U with no enemy in sight says
just "No enemy in sight", unless a boss is alive: then the boss, where,
and turned toward him, as before. O's lead to the enemies an objective
counts is unchanged. Tested: the forest failed by being seen, then K, "No
waypoints yet"; U in the forest and in the tomb's arena.

### 0211 O across the forest, and outdoors

The tester found O broken in the forest: it said the way out was not
open, handed on to X, and X said "Not in an area here" - outdoors there
is no room the map has - so O went round in a circle and never led to
the objective. And the way itself was not found: the objective is 150
metres off through the trees.

- The search (src/accessibility/navigation) held 16384 squares, about a
  hundred metres across; the forest's way needs more. It now holds
  65536 (the hash 131072), and a way up to 2048 points - the forest's
  is 748, and was cut short at 512. Toward a goal more than 3000 units
  off it leans harder toward the goal (weight 3, not 1.5), and a far
  search lets jumps in from the start rather than first failing on
  foot through every square.
- The route searches 4 ms a frame, not 2; a search still going is let
  finish when a door changes somewhere (the soldiers' own doors started
  it again and again); and O waits up to twenty seconds for a far way,
  saying once "The way is far: still looking for it. Stand still a
  moment", rather than "No way found" while it is being found.
- With the way out not open and the player outdoors, in no area, O
  leads on toward the next objective where the script meets one - "On
  toward your next objective: Stowaway aboard supply truck bound for
  rocket base, 151 meters, left" - or else the nearest way never tried.
  X outdoors says "Outdoors, out of the buildings" and chooses the
  nearest way not tried, instead of "Not in an area here".

Checked in the forest: from the start, the search finds the way to the
truck (755 points) in about five seconds standing still on this test
machine, and from the far east of the map as well; O then faces the
way. A walking bot that presses O at every turn did not reach the truck
in six minutes, stopped again and again by the edge guard on the
forest's slopes - the guard is kept.

### 0212 J says where you are, outdoors too

In the forest J began "0 areas explored", and the tester took it to mean
they were nowhere; and how many areas are explored is semicolon's to say,
as it does ("4 other areas explored"). J now says only where the player
is: outdoors - in no room the map has - "Outdoors, out of the
buildings"; in an area, "In the room with the way out, low down in the
level. 1 way out, 1 to a new area", with no count. Checked in the forest,
at the start and in the room with the way out.

### 0213 M says what a sighted player would see

The tester asked for M to describe the place as a sighted player sees it.
After the ground ahead - steps, ledges, drops, gaps, as before - M now
says, as a second line, what the eye meets to the left, ahead left,
ahead, ahead right and right, within forty metres, named as the
binoculars name it, with how far: "Left: grass ground, 37 meters; ahead
left: grass ground, 38 meters; ahead: open; ahead right: grass wall, 32
meters; right: grass wall, 20 meters." Then, where there are any, the
things to use and the people in view, in front and not behind a wall,
up to four: "In view: Button for a door, ahead left, 9 meters". Each line
is said on its own, within what one line of speech may hold (512
characters: one report of both was too long, and nothing was said).
Checked in the forest and the tomb's arena, with the command itself.

### 0214 M names what is seen as it looks

The tester asked for the things M describes to be named as they look.
The forest's trees were not among the things the mode knew: 160 of them
are placed as models of their own (misc_gamemodel, misc_model), not
painted on the rooms' surfaces where the props are read. Those models are
now read with the map's entities, named by their model path as surfaces
are by their shader (ETA_BspProp_Kind), and added to the things in the
rooms - a tree a box 80 units across and 256 high, anything else 48 by
72. (The entity reader's model buffer was 16 characters, enough for a
brush model's "*12" and not for a model path; it is now MAX_QPATH.) The
kinds learn "mapobjects/tree", "/trunck" (the forest's own spelling),
"/trunk" and "/fence". M then says, after the five looks, the kinds of
thing in view, up to four, with how many and the nearest - "You see: 9
trees, nearest ahead left, 10 meters" - a tree seen when the eye's line
to it ends within 160 units of its middle, its own trunk counting; and a
wall seen from outdoors with a room behind it is said as "a building".
Checked in the forest: "Left: open; ahead left: open; ahead: tree, 23
meters; ahead right: open; right: open. You see: 4 trees, nearest ahead,
23 meters."

### 0215 O leads to the Snooper rifle; no dropped-weapon countdown

The tester searched the whole forest for the Snooper rifle, the
Thompson and the Colt, and never found them. The rifle meets the fourth
objective, "Recover OSA M1S Snooper rifle": picking it up fires a script
trigger (t158, got_objective3) that meets it. O follows each objective
back to where the player sets it going, but only kept brushes - a place
walked into, a thing to break, a switch - so the rifle, a point entity,
was never among them. Entities now keep their origin, and a weapon_,
item_ or holdable_ on the way back to an objective is its place: the
forest gains objective 4 at the rifle's drop (-5720 4720 576), where the
Thompson lies too. The supply truck meets objectives 2 and 3 at once and
is nearer, and boarding it first would leave the rifle behind, so a place
that meets two objectives together is left until no other is open.
Checked in the forest, compound done: O says "On toward your next
objective: Recover OSA M1S "SNOOPER" rifle, 201 meters, ahead". The
notebook's objectives are read in the game's order: the four lines match
objectivemet 1 to 4.

A dropped weapon on T's list no longer says ", dropped, gone in N
seconds": the tester asked for the countdown gone. It is still let go of
when the game takes it away.

### 0216 K lists the gear not found yet

The tester then asked for the Mauser's scope and the Colt to be pointed
out: the forest drops them far apart, and nothing said where. After the
waypoints, K now lists each weapon the map lays out that the player does
not carry, the nearest of each kind, nearest first - "Sniper Scope, not
found yet, 150 meters, ahead left, 5 meters below you. O leads there" -
and O leads to the one chosen. One inside something to break says so;
one the level brings in later is left out; once carried, it is gone from
the list. Checked in the forest with only the starting weapons: K gives
the Sniper Scope, the Colt, the Snooper Rifle and the Thompson, and O
finds the way to the scope.

### 0217 The Load menu in categories; the game's volumes on Volumes

The tester found the Load menu not set out in categories as Options is:
the autosaves were behind the game's own switch, a button with no words
on it. ui/accessibility_tabs.menu gains a second kind of line, "item
MENU AFTER itemDef { name ... }", an item of the mode's own kept under its
own name (UI_AccessibilityAddItem; put in once however often the menus
are read). The Load menu and the paused game's Load page each get two,
before the list: "Saved games" and "Autosaves". Each is said as a
category, with ", showing now" on the one the list shows; Enter shows it
and says how many saves it holds - "Autosaves, 6 saves" (uiScript
etaSavesSay). The game's wordless switch is passed by. The menu opens
with "Load game. Saved games, 9 saves", and the list is named after the
category it shows. Checked on the paused game's Load page: Tab gives
"Saved games, category, showing now", "Autosaves, category"; Enter on it
"Autosaves, 6 saves", and the list then reads the autosaves.

The tester also found VoiceOver louder than the game. A game cannot set
VoiceOver's volume, so the game is turned up instead: Accessibility,
Volumes gains "The game's sounds" (s_volume) and "The game's music"
(s_musicvolume), Full down to Off, as on the game's System page.

### 0218 The way keeps clear of soldiers

The tester, in the forest, was led to the Snooper rifle past the
farmhouse's soldiers, and remembered a way round unseen. The route now
reads the soldiers alive in the level as it is planned (CS_ETA_ENEMIES,
from the server) and a square within 768 units (about 20 metres) of one
costs up to 16 squares more, the nearer the more, capped at 16 however
many are near: a way round is taken when it is worth the walk, and the
way through is kept when there is no other. With the farmhouse's
soldiers in (placed for the test), the way to the rifle turns north
short of the house at about (-40 3640), runs along the low ground to
(-136 4920) and west along y 4984 before climbing toward the barn,
instead of through the house along y 3672. At the start, with only two
soldiers in, O still leads to the rifle as before. The test command
(accessibilityNavSweep route) uses the same costs and prints how many
soldiers it kept clear of.

### 0219 Clear of soldiers yet to come in, too: the forest's tunnel

0218 kept the way clear only of the soldiers already in the level. The
tester found the way to the Snooper rifle unchanged: at the forest's
start two soldiers are in, and the farmhouse's are brought in only as
the player comes near, after the way is planned. The server's list
(g_main.c) now goes on, after the living, with those the level has yet
to bring in (aiInactive, a TriggerSpawn not yet alerted), where they will
come in, their kind written -(aichar + 1); U's and O's lists of the
living skip them, and the route keeps clear of them as of the others.
The tunnel the tester remembered is in the map: a passage under a roof,
x -1472 to -960 along y 5000 at the farmhouse's floor height (found by
a scan for floors with a roof overhead outside the rooms). From the
forest's start, with all 22 soldiers counted, the way to the rifle now
goes north past the farmhouse's corner to (-136 4952), west through the
tunnel along y 4984 to (-1416 4984), then up and on to the barn, where
it went through the farmhouse along y 3672 before.

### 0220 Out of the soldiers' sight

Past the farmhouse, with the Colt, the tester was led out onto a street
in the open where everyone could see them, crouched or not: 0218 kept
the way 20 metres from a soldier, and in the open that is no cover. A
square that a soldier within 2048 units (about 50 metres) has a clear
line to - from his eyes, 40 units over where he stands, to a crouching
player's head, 16 units over the square, through what is solid or opaque
- costs 4 squares more for each soldier who sees it, within the same cap
of 16 as the nearness. Each square's lines are looked along once and
kept, in a cache by square cleared as each way is planned. From the
Colt's drop to the Snooper rifle the way now keeps to the east and north
edges, through the tunnel, and over the high ground north of the barn's
soldiers before coming down to the drop; it took 2.2 seconds to find,
1.6 before. From the start, O still leads to the rifle as before.

### 0221 O turns at once; the way is looked for out of earshot

The tester asked for "Finding the way. A moment" and "The way is far:
still looking for it. Stand still a moment" gone: the ET mode's marker is
never waited for, and a game should not stop for its guide. With the way
keeping clear of soldiers and out of their sight, a far search costs
more - from the tester's own save, east of the forest's middle, to the
Thompson: 2.5 seconds of search, 1.2 without the sight lines.

- O with the way not known yet turns at once to the opening nearest the
  line to where it leads (ETA_OpeningToward), and says so as it says the
  way: "Facing toward Thompson, not found yet, 268 meters, 8 meters above
  you". The search goes on unheard - up to a minute on a slow machine,
  "no way found" only once it has found there is none.
- Once the way is known, it is said only if it goes more than 40 degrees
  from where the player was turned, and only while they still stand
  within 96 units of where they were: "Facing the way. 13 meters, then
  right. Thompson...". Walking by then, the ping leads.
- The way counts as known while it is looked for again (every five
  seconds, and on straying): the point it steers by is kept until the
  new way is ready. O pressed during those searches said "Finding the
  way" on a way it already had.
- A marker just set counts as searched for before its search begins.
- The search's share of a frame is 8 ms, not 4; the sight lines are
  looked along once per 64-unit cell, not per 32-unit square.

Checked from the tester's save: O on the Thompson said "Facing toward
Thompson..." at once, then "Facing the way. 13 meters, then right..."
when the way was found; three more presses, each "Facing the way.
Thompson..." straight away.

### 0222 The tunnel named; semicolon lists only places with things left

The tester, following O through the forest, never knew the tunnel north
of the farmhouse for the one they remembered, and was stuck in it: the
areas called it "the corridor with a ladder up", with "No ways out" -
its way on is its ladder up, onto the hill.

- On a level that begins under the open sky (the trace up from
  info_player_start meets the sky), an area named a corridor with no
  door is named a tunnel: "New area: the tunnel with a ladder up".
  CG_AccessibilityInTunnel: in such an area, or in no area with a roof
  within 320 units overhead, not the sky.
- An area with no doors out but a ladder in its name says the ladder is
  the way on: "The ladder up is the way on", not "No ways out".
- J says "In the tunnel..." (or "In a tunnel, outdoors" in no area); M
  begins "In a tunnel".
- Along the way, twice a second: "A tunnel ahead, N meters: the way goes
  through it" within 30 points (about 24 metres), once for each tunnel;
  "In the tunnel" going in, "Out of the tunnel" coming out.

Semicolon, back through the places explored, said place after place
with nothing left to take or do, and not the Colt's drop with its health
still there: it is outdoors, in no area. It now lists only the explored
areas with things left, and the places outdoors with things left too
(CG_AccessibilityThingsOutdoors: the known things in no area, grouped
within 15 metres, by the first one's name): "1 place explored with
things left, 1 of 1, outdoors, Med Health, 4 things left, right, 123
meters". With none: "Nothing left in the places explored".

### 0223 Semicolon: the full list again, with the places outdoors

0222 read the tester wrongly: they wanted the Colt's drop on the list,
not the places with nothing left taken off it. Semicolon is the list it
was - the explored areas with things left first, nearest first, then the
rest - with the places outdoors with things left (0222) among the first
part: "1 other place explored, 1 with things left, 1 of 1, outdoors, Med
Health, 4 things left, ...".

### 0224 Metres along the way, once it is known

Following the way to the Snooper rifle, the tester heard the metres go
up, not down: they were as the crow flies, and the way, keeping out of
the soldiers' sight, first leads away from the rifle by the forest's
edges. Once the way is known, the metres O says and the distance
callouts count are along it (CG_AccessibilityMarkerSaidMeters), kept
through each new search of it; O says so - "Facing the way. 13 meters,
then right. Thompson, not found yet, 578 meters along the way" - where
the first turn, before the way is known, still says the straight line:
"Facing toward Thompson, not found yet, 268 meters".

### 0225 Places outdoors stay on the list once emptied, named by what marks them

The Colt's drop was on semicolon's list only while something was left
there; with all of it taken, the tester found it gone. A place outdoors
where items or treasure were come across is now on the list as an area
is, things left or none - with things left among the first part, else
among the rest - and named by what marks it, a weapon before the health
and ammo beside it: "outdoors, by the Colt, 2 things left".

### 0226 The first turn says no number

The tester still heard the metres to the Thompson go up. A test bot
following O from their save to the Thompson heard them come down, along
the way - 409, 383, 349, 304, 261, 231, 195 - but O's first turn, before
the way is known, said the straight line: "Facing toward Thompson, 268
meters", and a moment later "578 meters along the way". It now says no
number - "Facing toward Thompson, not found yet, 8 meters above you" -
and the first number heard is along the way.

### 0227 Aimed at the head when the body is behind cover

The tester crept up behind the forest's tower sniper and kept missing
him. An enemy was taken as aimable if the line to his body or to his
head was clear, and the lock then aimed at the body either way: with the
body behind the tower's parapet and the head over it, the shots went
into the parapet. Now, the body's line blocked and the head's clear, the
lock aims at the head (16 units over the body's aim point, 18
crouching). Checked that the lock still takes the east tower's soldier,
108 metres off and 23 metres up.

### 0228 The lock takes whatever part is in the open

The tester asked that the lock go for another part of the enemy as the
moment changes, not the head alone (0227). Every frame the lock holds,
the chest is tried first; with its line blocked, the head, the belly,
the legs, then a shoulder either side - round a corner, one shows - and
the first in the open is aimed at. None in the open: the enemy is out
of sight, as before. The east tower's soldier still locks at 108 metres.

### 0229 Taken counts as come across, for the places outdoors

The tester found the Colt's drop on semicolon's list named by the health
beside it, not by the Colt. A thing counted for a place outdoors only
once marked known - come across within 15 metres and in sight, looked
for twice a second - and the Colt, picked up on the run, was taken
before it was ever marked. Taken counts as come across now: the place
is named by the Colt.

### 0230 Places outdoors kept with what is explored, and with the save

The tester still found nothing of the Colt's drop on semicolon's list: a
fresh test game lists it - "outdoors, by the Colt, 3 things left" - but
the things list knows only what has been seen since the level was last
started, and the tester plays on from saves. The places outdoors are now
written with the explored areas ("outdoor x y z left name" in
accessibility_explored_<map>.txt and its _saved copy, as the game is
saved) and read back with them from a save; one seen again since stands
in for its kept copy. Checked: the Colt taken, the game saved, quit, the
game started again and the save loaded - semicolon gives "1 of 1,
outdoors, by the Colt, 3 things left, right, 123 meters". A save made
before this build has no places outdoors in it: they come back once the
place is gone near again.

### 0231 A weapon carried marks the place it was taken from

The tester, playing on from a save made before 0230, asked for the
Colt's drop they had already emptied of the Colt to be on the list. A
weapon the map lays out only once, and that the player carries, is taken
as taken from there (ETA_ThingCarried): its place outdoors is on the
list, and the things not seen yet beside it are counted as left there
until the place is gone near again. One of several the map lays out, or
one the player may have brought from the level before, says nothing of
where they have been and is left out. Checked: the Colt given in a fresh
game, nothing come across - semicolon gives "outdoors, by the Colt, 3
things left, ahead, 252 meters".

### 0232 The way keeps clear of no one again

The tester took the long way round by the forest's edges, kept out of
sight, and was seen all the same, crouched or not: soldiers walk their
rounds, and see further than the 50 metres the way looked along. And it
was none of their asking, and a kind of cheating: a way that knows where
every soldier stands, and where those not yet come in will, knows more
than a player can. 0218, 0219 and 0220 are taken out - the costs near a
soldier and in his sight, and the server's list of soldiers yet to come
in - and the way is the shortest again: from the Colt's drop to the
tunnel 376 points through the middle of the forest, where it was 573
round by the edges. What came with them stays: the tunnel named (0222),
O turning at once (0221), the metres along the way (0224).

### 0233 Guards looking your way, and far kills, said

The tester, in the forest, found no way to the tunnel that kept out of
sight - and none was: every way over the river is watched, crouched or
not, by the gate guards (some 49 metres), the tower guards with their
binoculars (52 to 66) and the house guard's rounds. The mission is made
for a player who sees a guard turn their way and stops, or takes him
from afar before he reaches an alarm. That is what the tester asked to
be told. The game now tells the client which soldiers could see the
player and have not yet ("etawatch", AICast_EtaWatchers in
ai_cast_sight.c), by the soldier's own test - how far he sees, his field
of view, a clear line - changing nothing in the soldiers. Said: "Soldier
looking your way, left, 54 meters, 21 meters above you", once for each
as he turns their way; "Back in view" if he does again within ten
seconds; "Out of view" when none looks any more. "Has seen you" still
says the moment one does.

And a guard shot far off was not known dead: "Enemy down" is said only
within 15 metres, and the lock by itself let go silently. An enemy seen
alive, then dead, beyond that is said: "Down, ahead, 21 meters"
(ETA_DownFarWatch). A held lock whose enemy is lost from what the game
sends - out of sight, far off - says "Out of sight. Lock off", no longer
"Down". Checked in the forest: "Soldier looking your way, ahead left, 32
meters", then "has seen you" as he did; the gate guard shot from 21
metres, "Down, ahead, 21 meters".

### 0234 The rifle first, by the tunnel

The tester remembered the forest's tunnel as the way on: reached as the
two soldiers at its mouth turn to talk and the supply truck goes by, the
way the map is made - its script turns the tower sniper away as the
player goes in. O did not lead there. In a fresh forest it led to the
way out, the truck parked in the compound, past the Snooper rifle the
mission needs; and the shortest way to the rifle runs along the open
road past those soldiers and up the hill, the tunnel being some 25
metres longer.

Now an objective met by picking something up, not met yet - the rifle -
comes before the way out (CG_AccessibilityObjectivePickupPlace): "Your
next objective: Recover OSA M1S SNOOPER rifle, 249 meters". And when a
tunnel with a ladder up lies on the way - going by its ladder no more
than half as far again as the crow flies, and not been through yet - O
leads to the foot of that ladder first (ETA_TunnelOnTheWay): "The way
goes through the tunnel: to its ladder up, 181 meters". There, O leads
on up the ladder to the rifle. Checked before the bridge: the way runs
by the checkpoint into the tunnel's mouth and along it to the ladder;
from the ladder, up it and over the hill to the rifle, 136 points.

A cost on open ground near a tunnel was tried first and dropped: the
search, its estimate made too low, took over eight seconds and failed.

### 0235 Which way a guard faces

The tester, set on reaching the forest's north watchtower unseen and
knifing its guard from behind for his Mauser, could not tell which way
he faced - a sighted player watches him from below and climbs while his
back is turned. The nearest enemy not fighting - one the player can see
within 60 metres, or one within 10, heard if not seen - is said with
which way he faces, as he comes to be the one followed and as he turns,
once he has faced the new way for half a second: "Soldier, ahead, 10
meters, 9 meters above you, facing away", "... turning toward you".
Toward: within 45 degrees of facing the player (ETA_FacingWatch).

Checked in the forest: the slope from the checkpoint's east end up
behind the watchtower to its ladder, 56 metres, walked with the guards
in and none saw; below the tower, "Soldier, ahead, 10 meters, 9 meters
above you, facing away". The climb and the knife were not managed: the
guard's round passes a metre from the top of the ladder every few
seconds, and all six climbs tried were seen; nor can he be shot from the
ladder's foot, the platform hiding him.

### 0236 Ladders up on semicolon's list

The tester had once climbed to the forest's north watchtower and its
guard, and could not find the way back there: O leads to the rifle by
the tunnel, and "the slope behind the tower" cannot be walked blind. A
sighted player sees the towers from afar. On an outdoor map semicolon's
list now ends with each ladder up at least 4 metres high, nearest first,
and O leads to its foot: "the ladder up, 10 meters high, soldier up
top, ahead left, 47 meters, 12 meters above you" - "soldier up top" for
an enemy known within 8 metres of its top (ETA_LadderPlaces). The count
before the list says them apart: "1 other place explored, nothing left
in them, and 8 ladders up". Checked from the checkpoint's east end: the
first on the list is the watchtower's, and O leads up the slope behind
it, the way walked unseen in 0235's test, 54 points.

### 0237 A ladder's foot, and the knife

The tester, led to the forest's watchtower by 0236, heard "Marker
reached" three metres short of the ladder, and F there turned them to
the tower's wooden walls, things to break nearer than the ladder; a
climb begun from there "could not get onto the ladder". A marker on a
ladder up - semicolon's ladders, the tunnel's - is reached only at its
foot, within a metre (ETA_MARKER_LADDER_UNITS), and says "Marker
reached, at the foot of the ladder up. F climbs". A ladder chosen on
semicolon's list, in reach, is climbed by F before anything nearer is
turned to.

And the game's knife hint, given behind an enemy unaware of the player
within the knife's reach, where a stab kills at once, was said
"Sleeping, knife them" - wrong of a guard awake with his back turned.
Now "Unaware, in reach: the knife kills".

Checked in the forest: the tower's ladder chosen, the marker reached at
its foot, F climbed it - "Climbing up, 10 meters", "Top of the ladder",
the guard "ahead, 4 meters, has not seen you"; locked on, a step, and
the knife: "Down".

### 0238 Accessibility among the Options sections

The tester wanted the mode's settings inside Options, beside the sound
and its volumes and the key binds, as one organized place. ACCESSIBILITY
leaves the main menu and joins the Options screen's sections, after
DEFAULTS: CONTROLS (the key binds), SYSTEM (graphics, and the sound with
its volumes), GAME OPTIONS, MODS, DEFAULTS, ACCESSIBILITY
(accessibility_tabs.menu). That screen gives the keyboard to its page,
and the row of sections above was reached only by Escape; each page now
has the row too, after its own settings (UI_AccessibilitySetupSections):
Up from the first setting, or Down past the last, comes to the sections.
The copies are drawn clear, the game's row being where they are seen,
and kept out of the page's way - focused, the arrows move the pointer
onto an item's corner, and the Controls page's own tabs, under where
ACCESSIBILITY is drawn, took the focus.

Leaving the Accessibility pages opened from Options goes back to its
Controls page. The paused game's ACCESSIBILITY tab stays as it was.

And Up with nothing focused started from the menu's next-to-last item,
the loop stepping back before it tries: a menu's last item could not be
come to that way (Menu_SetPrevCursorItem). It starts one past the last.

Checked: the main menu is PLAY, LOAD GAME, OPTIONS ...; Options opens on
Controls, Up says ACCESSIBILITY, Enter opens the Accessibility pages,
Escape comes back to Controls, and Up again gives ACCESSIBILITY,
DEFAULTS, MODS, GAME OPTIONS, SYSTEM, CONTROLS.

### 0239 Up the marked ladder from a few steps off

The tester, led by the marker to the forest's watchtower ladder, was
brought up against the wall on its north side, short of the ladder's
foot, and F did not turn to the ladder. Walked as the marker leads, the
way stops three metres short where the slope steps up beside the tower;
F's ladder reach is two metres, and F turned to the stairs there - "Facing
down the stairs". With the marker on a ladder's foot within F's four
metres, F now takes the player to that foot and up the ladder, built
from the map's own ladder: its face, which way it looks, and the foot to
stand on. Checked: the marker followed to 1.6 metres short, F - "Climbing
up, 10 meters", the top, "Enemy Soldier, ahead, 4 meters, has not seen
you".

### 0240 At a ladder's top, the enemy first

The tester, up the forest's watchtower behind its guard, pressed F and
was turned to "Ladder down, behind, 1 meter", the way they had come. At
the top of one of the map's ladders, with an enemy within six metres on
the same floor, F now turns to the enemy: "Turning to the soldier, 3
meters, has not seen you. From behind, the knife kills". Not asked to be
in sight: on the tower's platform a line traced to him met its posts.
And a quiet alarm box there is only ever turned to, never pressed (as
before): pressed, it would ring. Checked: climbed by F, F again at the
top - turned to him; a step, "Unaware, in reach: the knife kills", the
knife.

### 0241 The ladder reached, kept for F

The tester, at the forest's watchtower, was also turned by F to the
ramp beside it. Once "Marker reached, at the foot of the ladder up" has
been said the marker is gone, and a step or two off the foot the ladder
was out of F's two metres, the ramp nearer. The foot of the last ladder
the marker was reached at is kept until another marker is on
(CG_AccessibilityLadderReached), and F within four metres of it climbs
that ladder, as with the marker still on (0239). Checked: the foot
reached, three metres back onto the ramp, F - "Climbing up, 10 meters".

### 0242 The turn to him is the lock's

0240 had F at a ladder's top turn the player to the enemy close by. The
tester asked why F, when turning to an enemy is the lock's: F is for
using things. F there now only keeps from taking them back down the
ladder, and says where he is: "Soldier, ahead, 3 meters, has not seen
you. The lock turns you to him". Checked on the watchtower: F said so
and left the view; the lock - "Locked, Soldier, ahead, 3 meters"; a step,
"Unaware, in reach: the knife kills", the knife.

### 0243 A ladder within F's few steps, marked or not

0239 and 0241 climbed a ladder from four metres only with the marker on
it, or just reached at its foot; any other way F felt for a ladder within
two metres. The tester, three metres from the forest's watchtower's
ladder, could no longer climb: F said "Nothing close". The ladder is now
found from the map - its foot within four metres across, at the player's
own level - whether marked, chosen on semicolon's list, or with nothing
chosen and nothing in the crosshair to use. Checked: three metres north
of the watchtower's ladder, F walked to it and up to "Top of the ladder".

### 0244 Round the ladder from behind

Led to the forest's watchtower, the tester ended up under the tower,
behind its ladder: F walked them into the ladder's back, and "Could not
get onto the ladder". F now, behind a ladder's face, walks round
whichever side is open - traced for the player's size - to its front,
then onto its foot, closer than from the front (six units, not twenty:
come at a slant, the player got on at the ladder's edge and stuck under
the tower roof's corner at the top). Checked: from under the watchtower,
F went round and up, "Top of the ladder"; from in front, as before.

### 0245 Accessibility within OPTIONS in a mission

0238 put the Options screen's sections, Accessibility among them, onto
each of its pages from the main menu. In a mission, Escape's menu has its
own row - SAVE, LOAD, CONTROLS, OPTIONS, SYSTEM, ACCESSIBILITY, EXIT -
and the tester, in OPTIONS there, found no Accessibility. Its pages -
CONTROLS, OPTIONS, SYSTEM - now get CONTROLS, OPTIONS, SYSTEM and
ACCESSIBILITY after their own settings, the same way: Up from the first
setting, or Down past the last. Those pages do not close one another, so
from within one the others are closed first. Checked: in OPTIONS, Up -
"ACCESSIBILITY", Enter, the Accessibility page; Escape, the in-game
menu; from OPTIONS, CONTROLS opened Controls.

### 0246 Key binds, one page

The mode's keys were on three pages of the Accessibility menu - getting
around, things and enemies, what you are told. The tester, used to Enemy
Territory's mode, which has them as one category, Key binds, found them
not unified. ui/accessibility.menu now has one page, KEY BINDS
(eta_acc_keys), with all twenty-two, in the old pages' order, taller than
the other pages to hold them; this patch gives it its spoken name and
closes it with the others. Checked: Accessibility, KEY BINDS - "Key
binds", the keys from "The way on, O" to "Stop speaking, F8", BACK;
Escape, back to Accessibility.

### 0247 Ladders are F's; stairs and ramps are X's

By the forest's watchtower F kept turning the tester to the ramp beside
the ladder. They asked, as Enemy Territory's mode has it, for the ramp
to be on X's list and the ladder on F. Now:

- Stairs and ramps are left out of what F turns to. They are walked,
  and named on X's list of the ways out. Chosen with the bracket keys,
  they are still turned to.
- The ladder within four metres is climbed even with a thing chosen
  with T further off than F reaches. Before, any choice kept F from
  the ladder, and F turned the tester toward the chosen thing's way,
  which was the ramp. A thing chosen within four metres still comes
  first.
- A ladder further than F climbs from, up to ten metres, is said where
  F would have said nothing was close: "Ladder up, right, 6 meters. A
  little closer, F climbs".
- A ladder's foot may be up to 128 units above the player, not 80: the
  slope below the watchtower falls away two metres from its foot.

Checked: six metres down the slope, "Ladder up, right, 6 meters…";
four metres off, F climbed to "Top of the ladder".

### 0248 "Climbing up" heard whole

Up the forest's watchtower, the tester heard "Top of the ladder" but
never "Climbing up". It was said, and then cut off at once: VoiceOver
does not queue, and right after it came "Step up" (the stairs callout,
at the ladder's foot), "Ladder" (the obstacle callout, as the ladder's
face came ahead) and the tower guard's facing cue. It was not left out
to save time. Now, while F climbs:

- The callouts of what is ahead - obstacle, stairs, furniture, ladder -
  are quiet. The crosshair's "Ladder" is too.
- The facing cue waits until "Climbing up, N meters" has been said,
  then comes as before.

Checked, timed: "Climbing up, 11 meters"; 1.4 s later "Soldier, ahead, 8
meters, 7 meters above you, facing away"; "Top of the ladder".

### 0249 To a ladder's front, and straight up it

The tester, led to the forest's watchtower's ladder, still ended up
under the tower, and could not climb from two metres there, crouched.

- The way led to a ladder chosen on semicolon's list ended at its foot,
  and from the south the last stretch to the foot was taken as clear
  through the ladder: the way stopped under the tower, behind it. The
  place said for a ladder is now a couple of steps out in front of its
  foot, as far as is clear, and the way goes round the tower's west
  side to it. F takes a ladder within 96 units of that place as its own.
- F behind a ladder (more than 16 units past its face): round its side,
  out first, still behind it, then forward past it, traced for the
  player's own size, crouched or not. Walled in behind it, as under the
  watchtower, a small room, F says "The ladder's back is to you: led
  round to its front", and leads there as O does.
- Off to one side of a ladder, F walks first to straight out in front
  of it, then in, onto its foot within eight units, not twenty: come at
  a slant, the player slid along the ladder as they climbed, off its
  edge, and stuck under the tower's roof.

Checked: crouched in front, 2 m off: up, "Top of the ladder". Beside it,
from the east, and from the west crouched: up. Under the tower,
crouched: led round, by the west side. Routes from the south and from
under the tower to the place: round the west side, ending in front.

### 0250 Kept to the ladder's middle

Next to the forest's watchtower's ladder, F climbed the tester into a
wall at the top instead of up beside the guard. Started a little to one
side - 21 units, under the "off to one side" walk 0249 added - the
player climbed along the ladder's edge and stuck under the tower's roof
at 1067, 2 m short of the top. Now every climb, however the ladder was
found, takes the map's ladder for its middle across, and while on it
steps sideways back to the middle when more than six units off.
Checked: 21 units right, and 21 left crouched, of the watchtower's
ladder: both up to "Top of the ladder", facing the guard; from beside
it, east and west, crouched: up.

And the game's own messages break lines with a written "\n": "Mission
Failed\nYou Have Been Detected" was read with a backslash and an n. It
is a full stop now.

### 0251 Where it crashed, kept

After knifing the forest's tower guard, with the alarm, the tester was
put back on the Mac's desktop with nothing said, and the Mac kept no
crash report: iortcw catches the crash itself (Sys_SigHandler), shuts
down and exits quietly, so there is no report to send. Now:

- The console is written as it goes to rtcwconsole.log, in the game's
  own folder - on a Mac, ~/Library/Application Support/RTCW/main - a
  new one each start (logfile 2 by default, not kept in the config).
- A crash writes, before the shutdown, "Crash: signal N" and the calls
  it was in, innermost first, each as its file, offset and name where
  there is one (backtrace and dladdr; the Mac and Linux).

Checked: the game sent a segmentation fault on purpose; rtcwconsole.log
ends with "Crash: signal 11. Where, innermost first:" and the calls,
then the shutdown.

### 0252 Not under the tower

F kept sending the tester into the space under the forest's watchtower,
behind its ladder, instead of to the ladder. Two causes:

- The way round to the ladder's front was free to go between the
  tower's legs, under the tower, and did. The way now keeps out of the
  space behind every ladder four metres or more high - a circle 80
  units across its middle, 90 behind its face - as it keeps off a spot
  the walk guide found blocked. A player already in there is let out.
- South of the tower, 5 m from the ladder but behind it, F said "Ladder
  up, ahead, 5 meters. A little closer, F climbs", and closer was under
  the tower. Behind a ladder F now says "Ladder up, ahead, 5 meters,
  its back to you: led round to its front", and leads there.

Checked, walking with the way: from under the tower, from the south-east
corner, and from 5 m south: each round the outside to "Marker reached,
at the foot of the ladder up. F climbs", then F up to "Top of the
ladder". The ways from five spots round the tower all keep outside its
legs.

### 0253 No knock while climbing

Up the forest's watchtower, the tester heard the wall's knock and took
it that they had come up facing a wall instead of the guard. They had
not: at the top they face the guard, and walking on goes to him. The
knock was the bump cue, played as F walked them onto the ladder at its
foot and off it at the top, pressed against it as it is meant to be. It
is quiet now while F climbs. Checked: at the top, facing south, forward
goes 1.7 m on toward the guard without stopping.

### 0254 F turns you round; the nearer one out of sight

- Led round to a ladder's front by F, the tester found it took too long,
  turning with O at each bend, and asked F to do the turning. While F's
  walk round lasts - its marker on "the ladder up" - the walk guide
  turns the player along the way as they walk, as it does with
  eta_autoSteer on; nothing else is steered. F says so: "led round to
  its front. Walk, and F turns you". Checked from under the watchtower
  and from 5 m south, eta_autoSteer off, holding forward only: round to
  "Marker reached", then F up to "Top of the ladder".
- By the watchtower, its guard above through the tower's floor, the lock
  took a soldier a hundred metres off, and the tester took it for wrong:
  it takes the nearest it can see. "Locked" now says a nearer enemy out
  of sight after its own direction: "Locked, Soldier, ahead, 103 meters,
  5 meters above you. A nearer one out of sight: Soldier, ahead, 10
  meters, 10 meters above you". At the top, it takes the guard:
  "Locked, Soldier, ahead, 2 meters".

### 0255 By a weak railing

The level lets some railings break under a soldier who dies against them
(trigger_deathCheck): the forest's watchtower has two, south and west.
He falls with the railing, and his rifle with him. A sighted player sees
the guard lean on the railing. The tester asked for the same:

- "Locked" says it: "Locked, Soldier, by a weak railing, ahead, 3
  meters".
- So does the facing cue: "Soldier, ahead, 9 meters, 8 meters above you,
  facing away, by a weak railing".
- While locked on, coming to one or leaving it is said: "By a weak
  railing: he falls if he dies there", "Away from the railing".

Read from the map's trigger_deathCheck brushes, and 16 units round them
for the soldier's own size. Checked on the watchtower: its guard stands
at spotn6a by the south railing, or at spotn6c by the west one beside the
alarm box, both said; spotn6b, the middle, is not.

### 0256 F never rings an alarm

Up the forest's watchtower, its guard down, the tester pressed F to go
down for his rifle, and the alarm rang a little later. F had pressed the
tower's alarm box, a metre from the ladder's top: the crosshair's
"alarm" hint counted as something F uses, and where F found nothing
else close it pressed the game's use key, which reaches a box a line
from the eyes misses - and a box the player presses rings, and fails the
mission (g_alarm.c fires its script trigger). Now:

- The alarm hint is not one F uses.
- The use key is never pressed with a quiet alarm box within 160 units
  ahead; F says "Alarm box: F never presses it, it would ring". A box
  ringing is still pressed: that turns it off.

Reproduced first: the guard dead, beside the box, F twice - "Mission
Failed. You Have Been Detected". After: the same, F twice, the refusal
said twice, no alarm in fifteen seconds.

### 0257 The alarm box left out; the ladder down turned to

After 0256, F up the watchtower beside its alarm box only said it would
not press it. The tester asked for the box to be put aside, so F could
work as usual. Now:

- A quiet alarm box is left out of what F turns to, and a box chosen
  with T is not F's to use (T still turns to it and says it).
- At a ladder's top with no enemy close, the ladder down two to four
  metres off is turned to, as F turns to a thing: "Ladder down, right,
  1 meter". A step on, F climbs down it as before.

Checked: the guard dead, two metres from the ladder beside the box - F,
"Ladder down, right, 1 meter"; a step; F, "Climbing down, 10 meters" to
"Bottom of the ladder". No alarm.

### 0258 Enter saves

Saving under a name of one's own took typing it in "Save As", Enter
("done editing"), Down to SAVE and Enter again. The tester asked for the
save made simpler. Enter in the save's name box now saves under the name
at once, by the game's own Save: a name already used asks "Overwrite
existing file?", and no name asks for one. Checked: "tow", Enter - "Game
Saved", and LOAD lists "tow"; "tow" again, Enter - "Overwrite existing
file?".

### 0259 What a soldier drops stays

The things list let a dropped weapon go thirty seconds after it fell,
taken for gone, from LaunchItem's thirty-second removal. That is the
multiplayer's rule: in the campaign TossClientItems clears the timer -
"dropped items stay forever in SP". The tester, back at the farm for a
Luger dropped there, found it gone from the list, and it was still
lying there; they remembered, from playing it years ago, picking up
everything left at the end of a level with no hurry. The thirty-second
expiry is gone: a dropped thing is let go of only when it is seen gone,
as anything else. Checked: the watchtower's guard shot, forty-five
seconds on, T: "Mauser Rifle, ahead right, 3 meters".

A soldier with no ammunition left drops no weapon at all (the same
function): a Luger not found where a soldier fell may be that.

### 0260 Seen at his eyes

The tester asked whether the lock only takes enemies ahead and not
above: a soldier up a slope shot at them, and they could not lock on to
him. The lock takes an enemy above as well as level ("Locked, Soldier,
ahead, 108 meters, 6 meters above you"), anywhere round when pressed,
but only with a clear line from the player's eyes to some part of him -
chest, head, belly, legs, a shoulder. Looking down over a crest, a
soldier sees the player and shoots with only his eyes showing, above
the head point. His eye level is now one of the parts tried: what he
sees from, he can be seen at. Checked: at the watchtower's top, "Locked,
Soldier, ahead, 2 meters"; below it, the guard on the platform is still
out of sight, as the player is out of his - the platform between.

0261-watchtower-names.patch: each ladder up in the semicolon list is
named after its watchtower, so the towers can be told apart. A ladder
at least 8 meters high with a soldier's post near its top is a
watchtower, named by its compass side of the map: "the ladder up the
north-east watchtower, 10 meters high, soldier up top". The marker keeps
the name up to the first comma. The outdoor names are copied into the
wider list buffer rather than written into it at the old width.

0262-alarm-boxes-to-shoot.patch: a quiet alarm box in sight within about
60 meters goes on T's list as a thing to break: "Alarm box, ahead, 12
meters. F turns you to it, to shoot it". F turns to it at any distance it
is in sight from, with the lock's quarter-degree nudge, and never presses
it; out of sight it says so. Shot out (the map gives each box 11 health,
two Sten hits), it is said - "Alarm box out" - and leaves the list. A
guard who runs to a broken box rings nothing (on_alarm1 in the forest's
script). Checked at the forest's gate: from the road east of the box,
T, F and a burst broke it; from the south and the west, where a wall
hides it, it is not listed.

0263-hidden-ways.patch: a level's hidden ways on semicolon's list after
the ladders, from a table by map. The forest has six, found by walking
its ground a 64-unit step at a time against what every guard sees, from
where he stands and as he turns, in seven moments of the level: the way
from the east watchtower down into the river west of the bridge, up
through the forest, to the road's bend where the truck drives on, seen
least along it; and the riverbed under the bridge, seen by no one. The
list's summary counts them: "and 6 hidden places". Nothing is said of any
guard. Checked from the tester's save below the east watchtower: all six
listed with distance and height, and O sets the marker on each.

0264-hidden-place-measured.patch: the forest's hidden places measured
again, from the tester's save, against every guard as he turns and
walks, once every two and a half seconds for six minutes, rather than at
seven moments. The five steps of the hidden way were seen part of the
time by the gate's patrolling guard, and the last of them all of the
time by the north-east watchtower's guard; the tester was spotted at the
first within seconds. Only the riverbed under the bridge, seen by no one
in any of the 150 moments, is kept: "and 1 hidden place".

0265-alarm-box-any-area.patch: a quiet alarm box in sight within about
60 meters is on T's list from whatever area the player is in. It is shot
from where it is seen, not walked to; from the forest's river west of
the bridge the gate's box, 26 meters off in the road's area, had been
known and never offered.

0266-hidden-way-round.patch: the forest's hidden way round the gate, 18
steps on semicolon's list, first and in walking order however near each
is - the tester asked for an order that does not change as X's does. It
was measured east of the gate, beyond the second gate guard's 49 metres,
every spot against every guard as he turns and walks, and walked in the
tester's save with the guards seeing: east along the truck's road, over
the hill and through the valley to the north-east watchtower's ladder,
unseen; then, once that tower's guard is down, west through the woods to
the road's bend, where the truck drives on. Each step's straight line to
the next is unseen too. The list holds up to 64 places outdoors, so the
steps are not pushed off it. The riverbed under the bridge stays listed.

0267-j-at-step.patch: J and F1, standing at a step of a level's hidden
way (within 3 meters across, 2 up or down), say it first: "At hidden way
5 of 18: high on the hill. In the grassy street with stairs up...".
Outdoors one area runs on for a hundred meters and more, and the tester
heard the same place at every step. Between steps, nothing is added.

0268-weapon-reach.patch: the lock (U, and by itself) and Shift+U take
only enemies within the weapon in hand's reach, by the game's own
numbers: where, standing still at the steadiest aim, half the shots
still strike a soldier - Sten and Thompson 37 meters, MP40 and Venom 44,
FG42 55, Garand 89, Mauser 111, Luger 28, Colt 24, silenced Luger 18;
scoped rifles the game's longest shot; the knife 1.6 meters; the Tesla
and the flamethrower their own ranges. Grenades, dynamite and the
Panzerfaust have none. With only enemies beyond it: "Soldier, ahead, 62
meters: beyond the Sten's reach, 37 meters". The tester was locked on to
soldiers a hundred metres off and more.

0269-step-marker-name.patch: the marker set on a hidden way's step is
named by its number alone, "hidden way 1 of 18", which its name has room
for: it had said "Facing toward hidden way 1 of 18: the road south-east
of the", cut off. Checked with it: the distances said - on semicolon's
list, and walking in, "45 meters to marker", "22", "7", then "Marker
reached" - match the map to within a metre.

0270-marker-straight-line.patch: the metres to the marker - as it is
walked to, and on O's turn - said as the crow flies again, rounded to
the nearest metre, never along the way. The tester, walking the forest's
hidden way, found the straight line to the step easier to judge. The way
is still what the beacon and O follow. Checked: walking in to a step from
60 metres, "45", "22", "6 meters to marker", then "Marker reached".

0271-hidden-step-straight-line.patch: O, with a step of a level's hidden
way or a hidden place on the marker and no worked-out way to it from
where the player is - from inside a tree's trunk, or off the ground the
way is worked out on - turns the player straight at it and says so:
"Facing hidden way 3 of 18 in a straight line, 20 meters. If a tree or a
rock stops you, step to one side, and O again". Before, the second
press went on to the way out, and in the forest that is the tunnel past
the gate's guards. The tester heard "no way" on hidden way 3. Checked:
from thirty spots round hidden way 3 and from the tester's save, O found
the way every time and the step was reached; the straight line was not
seen, since nowhere tried left O without a way.

0272-update-popup.patch: a newer test build offered as the Enemy
Territory mode offers its own, in place of F12, which the tester asked
for. As the main menu comes up, "Checking for updates", then "You have
the newest test build" or "Could not check for updates"; a newer one
opens a popup - "A new version is available: test build N" - with
Download and Later. Download fetches and checks it, then a second popup
offers Restart now (the game closes and opens again as the new build)
or When I quit (the new build goes in as the game is quit, and nothing
is opened after: ETA_MacUpdate_ScheduleAppReplaceThen). Accessibility's
first page has Check for updates, which offers it again after Later.
The popups are in release/rtcw/ui/accessibility.menu. Mac only, as
before; on Windows Check for updates says the new build is on the
downloads page. Checked: built for Linux, and the Mac code compiled for
syntax on Linux; the popups not opened in a game here, since the update
code is the Mac's.

0273-hidden-step-reach.patch: hidden way 3 in the forest, from the
tester's own save. Two things kept them from it. A step of the hidden
way sits on open ground, often up a slope - hidden way 3 is two to five
metres above the road - and "Marker reached" asked for three metres:
from below on the slope the tester could not get it to count. A hidden
step is now reached within five metres across and three up or down.
And O, a few metres from the step with no way the search could take
from where the player stood - by a tree, or on the slope - said "No way
found to hidden way 3. Turned straight toward it", which the tester
took for the mode giving up. For a hidden step it now says what 0271
says: "Facing hidden way 3 of 18 in a straight line, 7 meters, 2 meters
above you. If a tree or a rock stops you, step to one side, and O
again". Checked from the tester's save: O at spots on the slope below
the step, 8 and 6 metres off, then reached at 5; and from where the
save stands, O and forward to "Marker reached, hidden way 3 of 18". The
"No way found" itself was not seen here, so its new words were not
heard in a game.

0274-tunnel-side-door.patch: the forest's tunnel the walkthrough's way.
The tester, having watched a sighted player's run, asked for the way to
the tunnel to be the one a sighted player takes, and for the waypoint to
the tunnel to follow it. The walkthrough (Nadia Varkovsky's RTCW FAQ)
goes as the hidden way already did - the road east, over the hill and
down the little valley, the north-east watchtower's guard and its box -
then: "Run all the way to the tunnel then reach the opening to the right
near the end before B.J. gets spotted. Open the door and travel along
the long corridor to climb the ladder at the far end." The way-finder
could not take that door - it swings open for about two seconds and
shuts - and O's "the tunnel's ladder up" led along the open road past
the two soldiers at the tunnel's far end, out and up the stairs to the
ladder's top.
- The hidden way gains five steps, 19 to 23 of 23: the tunnel's north
  wall behind the truck; the side door, "F opens it, walk straight in";
  the corridor behind it; the corridor's turn west; the foot of the
  ladder up at its end.
- O, outside the tunnel on the way to it, leads to the side door first
  (eta_tunnelDoors): "The way goes through the tunnel, by its side door:
  21 meters, ahead, west. F opens it, then walk straight in: it shuts
  again", and on reaching it, "Marker reached, the tunnel's side door. F
  opens it, then walk straight in". Through it, O leads on to the ladder.
Checked from the tester's save, guards active, the tower's guard taken
down first: the truck set going at the bend, then along the tunnel's
north wall 6, 12 and 18 seconds behind it, F at the side door and
straight in - into the corridor each time, neither soldier seeing the
player (they face the truck). And O, pressed at the bend and in the
corridor, gave the words above. The ladder's top, the machine-gun nest
and its three soldiers, are beyond these steps.

0275-hidden-way-tested-line.patch: between the forest's hidden-way steps
the sound and O follow the line the way was tested along, not the
way-finder's shortest way. The tester, following the sound from their
save, was still seen. Walked step to step along the tested line with
the guards awake, nobody saw the test player; the way-finder's own way
between two steps is the shortest, and cuts across ground the guards
overlook - a sighted player crosses it in a moment, a player finding the
way by ear is there long enough to be spotted. With a hidden-way step
(or the tunnel's side door) on the marker, the steer point is the line
point two on from the nearest one, toward the step (eta_testedLines:
route out east, over the hill, the north-east watchtower, the woods to
the bend, the tunnel's north wall, the side door and the corridor - 159
points); from further than 256 units off it, back to its nearest point.
On the line its next point is walked to straight (onWay), not round to
the nearest opening, which on the slope up to hidden way 11 turned the
test player off the line and back. Checked: from the tester's save,
guards awake, following O and the forward key toward hidden way 14,
nobody saw the test player as far as the slope up to hidden way 11,
where the opening search turned them to and fro - the change to walk
the line straight came after, and its own run was not completed: the
test machine's game stopped taking key presses after loading a save.

0276-line-point-by-point.patch: 0275's line, walked. Followed from the
tester's save by O and short walks, the guards awake:
- Two points ahead cut the corner after hidden way 11 into a grass bank,
  and the narrow ridge west of it was overshot, down the slope. The
  steer point is now the line's next point (some 2 metres), its corners
  hugged. Three runs from the save reached hidden way 14, the north-east
  watchtower's foot, nobody seeing the test player; with the tower's
  guard down, on through the woods to the bend, again unseen.
- The tunnel's side door: "Marker reached" came three metres off, F
  said it was too far, and the test player, walking on, was late for
  the door. Then, right against it, the door would not swing open - it
  swings away from the one opening it, and has no room. Its point is now
  1.5 metres in front of it, reached within 24 units, and F opens it at
  once; the hidden-way steps' five-metre reach leaves it out.
- Hidden way 19 moves back to the road's north side by the bend, 37
  metres from the soldiers at the truck, with "wait here a while for
  the truck to drive into the tunnel": waiting at the old step 19, 12
  metres on, the test player was seen.
Not yet sure: from step 19 to the side door the tunnel's two soldiers,
turning about the truck, saw the test player in one of two runs after
an 18-second wait; the walkthrough's "before B.J. gets spotted" is a
matter of timing there.

## 0277-way-steps-named-as-places.patch

The tester: there is no hideout in this level, so "hidden way" and
"hidden place" mean nothing. The 23 steps of the forest's way, and the
riverbed under the bridge, are now named as places look, like every
other place on the list: "the road south-east of the east watchtower",
"the tunnel's side door", "the riverbed under the bridge". Semicolon's
summary says "and 24 places along the way". The marker keeps a step's
name up to its first comma. What steered by the "hidden" in the name -
the straight-line facing, the five-metre reach, the tested line - now
asks whether the name is one of the level's steps
(CG_AccessibilityWayPlaceNamed).

## 0278-snooper-rifle-named.patch

The tester, taking up the Snooper rifle, heard only its rounds - "4, 0
more" - and no name. With its scope off the rifle is the game's Garand,
whose item has an empty name, kept so it can't be given on its own.
The weapon's name now says "Snooper rifle" for it, an empty item name
falls back to "something", and "beyond the ...'s reach" takes the same
name as the weapon switch.

## 0279-machine-gun-nest-named.patch

The tester, sent back to the forest's machine gun nest for a helmet,
could not find it on semicolon's list: it was there, as "the grassy
open ground with a ladder up", behind the way's 24 steps. A place
outdoors with a mounted gun (misc_mg42) in it is now "the machine gun
nest"; indoors, "the room with a mounted gun". And the list starts with
the places that have things left, nearest first, then the way's steps
in their fixed order, then the rest: in game, "1 of 35, the machine gun
nest, 3 things left".

## 0280-scope-and-silencer-as-upgrades.patch

The tester asked for the Snooper's scope, and the Luger's silencer, to
be said as an upgrade of the weapon in hand rather than as another
weapon. Putting one on or taking it off now says "Scope on", "Scope
off", "Silencer on", "Silencer off". Switching to the silenced Luger
from another weapon names it "Luger, silencer", in the same way as
"Snooper rifle, scope".

## 0281-truck-boarded-from-behind.patch

The tester, at the end of the forest, could not get into the supply
truck. O had put the marker on the way out, in the truck's bed, and
said "Marker reached, the way out" two metres from it - at the truck's
side, through its side wall. The truck is boarded from behind, up its
ramp. O now says "Way out: the truck, boarded from behind. To the back
of it", and leads there; reached within 48 units, it says "Marker
reached, the back of the truck. Facing up its ramp: walk straight in,
then stand still, and it leaves with you", and turns the player up the
ramp. From the tester's own save: O led round to the back, walking
straight on met "Stowaway" and "no alarms", and the ending began.

## 0282-rocket-lift-and-train.patch

The tester, in the rocket base, found the level almost playable, but:
the lift's controls were each only "Button", the lift hard to work, and
the train left without them - pulled, it went, and they could not get
up onto it.

- The lift. Its lever is three invisible triggers, one for each height
  the lift stands at, and two call buttons outside: they were three
  "switches" left, "Button" at the crosshair, and "Done" once pulled.
  Named now by what the level's script calls what they work: "Lift
  lever, up" at the bottom, "Lift lever, down" at the top, "Lift lever,
  stops or starts it" on the way, "Lift call button". Said at the
  crosshair in place of "Button", never done, and only the lever at
  the player's own height is on T's list. The shaft's areas are "the
  lift", not "the small room with 2 ways out".
- The train ("train1"), a ride as the first mission's tram is, ridden
  on top: T lists "Train, jump onto it" and "Train lever". Its lever is
  four metres from it, and it leaves two seconds after it is pulled;
  its top is a little higher than a step. F on the lever says "The
  train leaves in 2 seconds. Turning you to it: walk 4 meters and jump
  onto it", and turns the player to it. Then "On the train", "The
  train is moving. Stay on it", and J says "You are on the train".
- Riding the train, its wheels and load moving along were "Run behind
  left! Walls closing", and its start "The floor under you is cracking
  and tilting": not said while carried by the train or a lift.

In game: the lever pulled, walking on and jumping put the test player on
the train, which carried them to its far end.

## 0283-lift-not-here.patch

The tester, past the train in the rocket base, pressed F at the second
lift again and again, and nothing happened. That lift starts at the
top, and the level does not let its call button bring it down until it
has sent it down once itself - with two soldiers in it, a few seconds
after the player passes a spot on the bottom floor. Its lever at the
bottom, in the empty shaft, was on T's list all the while.

- A lift's lever is on T's list only with the lift there, at its
  height; at the crosshair, without it: "Lift lever, but the lift is
  not here".
- A call button pressed, and the lift not moving within three seconds:
  "The lift did not come. The level holds it where it is for now:
  something else sends it, later. Wait nearby and listen for it
  moving, or find another way".
- Near a lift worked by its lever, not in it: "The lift is moving,
  above you", "The lift is here, ahead right, 3 meters", "The lift has
  stopped, above you".

In game: the call button at the bottom said the lift did not come; past
the spot, "The lift is moving, above you", then "The lift is here" with
its two soldiers; stepped in, "Lift lever, up", F, and up it went -
"Lift lever, stops or starts it" on the way, "Lift lever, down" at the
top.

## 0284-lift-here-use-lever.patch

The tester: the second lift did come down, with its soldiers; then,
to go up, F on its button did not start it. That button only calls the
lift; with the lift there it does nothing, and the lever inside sends
it. And T, outside the lift, offered the button, not the lever.

- The call button pressed with the lift there, at its height: "The lift
  is already here, behind right, 2 meters. This button only calls it:
  step in, and F on its lever inside sends it. T finds the lever once
  you are in".
- With the lift there, the call button is off T's list.

In game: the lift down, F on the button said so; stepped in, T: "Lift
lever, up, ahead, 1 meter. F uses it".

## 0285-objectives-before-way-out.patch

The tester felt the way out did not follow the level's script, in the
whole game. In the rocket base it did not: at the start O said "Way
out, 16 meters" - the exit right by the truck the player arrives in,
shut until the rocket's launch is stopped, at the other end of the
base. O led to an objective only when it was something to pick up.

- O now leads to the next objective in the notebook's order that the
  script meets at a place - the lowest-numbered not met yet, the
  nearest of its places - before the way out: "Your next objective:
  Locate Main Control Room, 76 meters, behind, west, 11 meters above
  you. The way out comes after it". A place that meets two objectives
  at once and ends the level, the forest's truck, still comes last; an
  objective met at the way out itself is the way out.
- The way to it is worked out over the floors alone, and the rocket
  base's goes down a lift, along by the train and up another lift. With
  no way on foot - or ten seconds' search without one, with a lift or
  the train at the player's own level - O leads on by the nearest lift
  or train not just ridden: "No way on foot found to your next
  objective from here: it goes by a lift, 4 meters, ahead right. O
  again leads there". To the lift's call button at the player's level,
  or the train's lever; reached: "Marker reached, the lift's call
  button. F calls the lift; once it is here, step in, and F on its
  lever sends it", or "Marker reached, the train's lever. F pulls it;
  then at once walk to the train and jump on".

Not yet: an objective the script meets with no place - a count of
enemies, a thing done anywhere - still leaves O on the way out, as
before.

## 0286-rocket-way-out-after-bridge.patch

The tester, on the rocket base's way out, crossed the hanging bridge;
it falls, as the level makes it, and they dropped into the train's
tunnel. O then led back toward the truck - the way out is beside it -
with no way it could find there on foot, and the tester was lost.
Played through here: the first two objectives met, the last door let
open, the bridge crossed and fallen through.

- From the tunnel: "Your next objective: Locate exit ..., 41 meters,
  13 meters above you", "No way on foot found ...: it goes by a lift,
  46 meters", then along the tunnel to "Marker reached, the lift's call
  button"; F there: "The lift is already here ... step in, and F on its
  lever inside sends it".
- F, pressed at the call button or the train's lever, lets go of it: in
  the lift, F on the lever said "A step closer, and F uses it" for the
  button behind.
- An objective's place is an invisible strip the script meets it on,
  across a doorway: reached only on it, within 24 units. "Marker
  reached" two metres short, again and again, and the objective not
  met.
- A lift is the way on only to another floor, more than four metres up
  or down: from beside the first lift's top, the exit objective on the
  same floor was sent back down the lift.
- "Still no way to your next objective. On to the way out instead"
  goes on to the way out, not straight back to the objective: it went
  round the two without end.

In game, after the lift: "Objective done: Locate exit and proceed to
the Outer Compound", then "Way out, 46 meters", to within 4 metres of
it, where the way goes through a grating to break - said so.

## 0287-lift-as-played.patch

From a test player that plays from the speech alone - O, walking the
way, doing what it is told - through the rocket base's way out, from
the fall through the bridge:

- "Marker reached, the lift's call button" three metres off, and F
  "too far", again and again: the call button and the train's lever
  are reached within 48 units.
- Down in the tunnel, led to the lift's button and the train's lever in
  turn, whichever was nearer as it walked: a lift first; the train only
  with no lift to take.
- "The lift is already here, right, 3 meters": left to turn by guess,
  it walked past. Now "Turning you to the lift: walk straight in, then
  F on its lever sends it", and it is turned to it.
- Ridden up, O led back down to the lever at the bottom, chosen with T
  before the ride: a lift lever pulled lets go of T's choice, and of
  the marker on it.

In game, the test player, from the tunnel: to the button, turned to
the lift, in, T, F on the lever, up, and on to "Objective done: Locate
exit and proceed to the Outer Compound".

## 0288-lift-marker-break-ahead.patch

More from the test player, on the rocket base's way out:

- Turned straight at the lift's middle from its call button, it walked
  into the lift's side: the way in is round a corner. Now "The lift is
  already here, 3 meters. This button only calls it. The marker is
  inside the lift: follow it in, then F on its lever sends it", the
  marker in the lift, and O leads in by the way round its walls;
  reached within 40 units: "Marker reached, in the lift. T finds its
  lever; F on it sends the lift".
- "The way goes through something to break. Break it to get through: T
  lists it" - and T, in another area, said nothing was left there. It
  now says where along the way: "The way goes through something to
  break, 96 meters on along it, right. Once there, T lists it and F
  turns you to it". The rocket base's way out is that: a metal grating
  in a crawlway, beside the exit, broken to get out.

## 0289-rocket-start-truck.patch

The tester, at the start of the rocket base, went round in circles. The
level starts in the back of a truck, its tailgate up: a script mover,
opened from an invisible trigger with the door's crosshair. The way
went through it as through nothing, and nothing said to open it: the
test player walked against it for eight minutes.

- A script mover that an invisible trigger with the door's crosshair
  opens is a door: the tailgate. Shut while not tipped down.
- A shut door ahead is looked for low down too, not only at eye
  height: the tailgate stands knee high above the truck's floor.
- Shut in, with no way anywhere: "A shut door, ahead right, is the way
  out of here. Turning you to it: F opens it"; or, further off, past
  the crates on the truck's floor, "Shut in: the way out of here is a
  shut door, 2 meters, behind left. O leads to it, and F opens it
  there", and on reaching it "Marker reached, the shut door out of
  here. F opens it".
- A lift is kept as ridden from the moment its lever is pulled: the
  frames that see the ride are not all run, and ridden down, the test
  player was sent straight back up the same lift.
- The call button's and the train's lever's own reach, from 0287, is
  undone: on the first lift's top floor the way ends three metres from
  the button, and "Marker reached" never came. F there says how much
  closer to step.

In game, from the start: the test player was led out of the truck by
its tailgate, to the first lift's call button, and in.

## 0290-things-list-after-lift.patch

The test player, ridden down the rocket base's first lift, pressed T
and F on the lever to go on, and nothing happened: T still had the list
it made at the top - the lift's shaft is one area - and offered "Lift
lever, down, ahead, 13 meters", the lever at the top, and F turned
toward it rather than pulling the one in front. T's list is made again
once the player is more than 96 units higher or lower than when it was
made. In game: up, T, F, down, T, F, up again.

## 0291-whole-script-lift-sender.patch

- The level's scripts were read 64 KB at a time, and their lines kept up
  to 1024: nine of the game's are longer (the dam's is 110 KB), and the
  rocket base's two have 1533 such lines. What came after - who rides
  the second lift down, objectives and unlocks late in the file - was
  not read. Now 160 KB, and 4096 lines.
- The tester, at the rocket base's second lift, pressed its call button
  again and again and got stuck: it starts at the top and comes down
  only with two soldiers in it, sent by the script once the player
  passes a spot nearby. Read from the script - the lift's lever, the
  soldier whose spawn pulls it ("toggle_by_ai"), the player event that
  alerts him, the trigger that fires it - the call button now says
  "The lift did not come: the level sends it down by itself, with
  soldiers in it, once you pass a spot 20 meters away, behind. O leads
  there; then come back here, ready for them. Passing it also starts a
  countdown: the rocket launches about 2 minutes later unless its
  launch is stopped" - the last when that event starts a countdown.

## 0292-not-the-lift-stood-in.patch

The tester had trouble finding the rocket base's control room: up the
second lift, its way on is a ladder and doors above, and O, its search
slow, offered "it goes by this lift" - the lift just come up in, which
goes no higher. A lift is no longer offered as the way on while the
player stands in it, at the end of it the objective lies beyond - at
its top for one above, at its bottom for one below - as high and as low
as it has been seen to go. Beside the first lift's top, at the start,
it is still offered: the way to the control room goes down it first.
In game: in the second lift at its top, "Facing the way. Your next
objective, 15 meters, 7 meters above you"; beside the first lift's
top, "it goes by a lift, 4 meters, ahead right".

## 0293-way-by-lift-wording.patch

The tester, before the rocket base's first lift, heard "No way on foot
found to your next objective from here: it goes by a lift" and took it
for a fault. Said now as the way: "The way to your next objective goes
by a lift: to its call button first, 13 meters, ahead left. O again
leads there" (or "by the train: to its lever first"), and at it, "The
way to your next objective goes by this lift. If it is not here, its
call button brings it; step in, and F on its lever sends it".

## 0294-last-ridden-lift.patch

The tester, down the rocket base's first lift and on toward the train,
was turned back toward the bedroom by the lift's top. A lift ridden was
kept from being the way on for three minutes only; slow at the bottom,
fighting or looking for the train, the tester was offered the same lift
back up. Now the lift or ride last carried by is not the way on until
another has carried the player. In game: up the first lift and down
again, O at its bottom: "The way to your next objective goes by a lift:
to its call button first, 78 meters, left" - the second lift's.

## 0295-tailgate-trigger.patch

The tester could not get out of the rocket base's truck at the start.
Its tailgate is opened from an invisible strip a step inside it, and
"Shut in: ... O leads to it, and F opens it there" led to the tailgate
itself, past the strip: F there did nothing. Led now to a step short of
the strip, F turned toward it. In game, from the start: "Marker
reached, the shut door out of here. F opens it", F, "Open door", and
out of the truck.

## 0296-truck-tailgate-name.patch

The tester asked for the rocket base's truck's back to be called what
it is, not "a shut door". A script door whose script is a truck's is
"the truck's tailgate": "Shut in: the way out of here is the truck's
tailgate, 2 meters, behind left. O leads to it, and F opens it there",
"Marker reached, the truck's tailgate. F opens it", F's list "Truck's
tailgate", the crosshair "Truck's tailgate, F opens it" and, opened,
"Truck's tailgate, open". In game, from the start, out of the truck.

## 0297-objective-button.patch

The tester asked whether the rocket base's launch button was on T's
list. It was, as "Button". A button or switch whose script event meets
an objective ("objectivemet N") is now "Button, objective N", and T
says what F does: "1 of 1, Button, objective 2, ahead, 2 meters. F
presses it: Terminate launch of V2 rocket". The script is read after
the switches are named, so the name is made as it is said.

## 0298-lift-first-other-floor.patch

From the tester's save in the rocket base's bedroom: O found a way on
foot to the control room by jumps no one can make - "Jump up, behind",
onto the bed, again and again - and the test player went round the
bedroom for almost two minutes before O gave it up for the lift. With
the next objective more than four metres up or down, and a lift not
just ridden on this floor, O now leads to the lift at once: "Your next
objective: Locate Main Control Room, 76 meters, above you. The way goes
by a lift: to its call button first, 11 meters, right", the call
button chosen as a thing, so F there presses it. In game, from the
save: the bedroom, the door, the call button, in the lift and down, in
50 seconds.

## 0299-objective-kept.patch

The tester found O confused in the rocket base: press by press it led
to the lift, the control room, the way out, the bedroom. With no way
found to the next objective twice from the same spot, O gave it up for
the way out - "Still no way to your next objective from here. On to the
way out instead" - and the next press went back to the objective. The
next objective is kept now: "No way found to your next objective from
here yet. X lists the ways out of here, and T what is left to do; O
tries again from wherever you go". The way out comes only once no
objective with a place is left.

## 0300-near-lift-and-drops.patch

The tester chose the lift on T in the rocket base, walked off toward
it, and found it gone from T, with only the control room left, which
cannot be reached without the lift. T lists the things of the area the
player is in, and the lift's call button was in another. A lift's call
button or lever, or the train's lever, on the player's floor and within
40 metres, is now on T wherever the areas put it, come across or not.
In game, from the tester's bedroom save: "1 of 1, Lift call button,
right, 11 meters", and still there after Backspace.

With the narrator in src/accessibility/hud/hud_narrator.c: what a
fallen soldier drops lands together, a weapon and its ammo, and only
the nearest was placed - "2 things on the ground, nearest Thompson,
ahead, 3 meters". Each is placed now, nearest first: "On the ground:
Grenade, right, 2 meters; Thompson, ahead, 3 meters; Ammo for Thompson,
ahead left, 4 meters".

## 0301-lift-named-far.patch

From the room the rocket base begins in, the lift is 46 metres off,
too far for O to lead to it first, and O named only the control room,
14 metres up. The tester, having let go of the lift with Backspace,
took it for a place no way led to. With the next objective on another
floor and a lift too far off to lead to first, O now says it: "Your
next objective: Locate Main Control Room, 122 meters, right, west, 14
meters above you. The way goes by a lift, 46 meters off, and on from
there". It still leads toward the objective, whose way goes by the
lift. In game, from the start: O, Backspace, O says the lift again, and
the test player is out of the truck, at the lift and down it in two
minutes.

## 0302-t-this-room.patch

The tester found the rocket base's launch button hard to come to, and
asked for T to list only the room they stand in. What was in sight from
another area within ten metres - through a window, a doorway - was on
T; now only within about three, the switch set in the wall beside the
player. The alarm box in sight, which the forest needs, stays. The lift
controls kept on T from 40 metres off (0300) are gone again: that came
of a report that was about O, not T.

A button that meets an objective is named by what the map calls what it
sets off, when that is words: the rocket base's "abort_launch" makes it
the "Abort launch button, objective 2", where the tester heard
"Button, objective 2" and found it no name. A name with a number in it
stays "Button, objective N". In game, from the bedroom save: T says
"Nothing left in this area. 1 thing in other areas", and the test
player is at the lift, in it and down in 47 seconds.

## 0303-level-trail.patch

The tester, past the rocket base's abort button, could not find the way
on, and asked for the game's own data to be used. O aimed straight at
the exit objective, a hundred metres off, and the way-finder, which sees
the map's stone but not its movers, found none. The level's script has
the way: the player's own triggers, numbered in the order they are
walked into - "action11" down by the rocket, "action12", "13", "14"
past the soldiers, "action18" by the front doors, "18a" and "18b" at
each end of the hanging bridge, "action20", and "action21" where the
exit objective is met. From the objective last met, O now leads by
them, one at a time: "Your next objective: Locate exit and proceed to
the Outer Compound, 102 meters. The way there goes on as the level
leads: 7 meters, right, 7 meters below you". A step is reached by
walking into it; how far along is kept by map in a cvar, so a save
loaded again keeps it. Before the first objective, and to an objective
met at no numbered trigger - the abort button - O leads as before.

Where the map shows no way to the next step, on the same floor and
near, it is over something that moves: O faces it in a straight line,
"the map shows no way there, so it goes over something that moves, a
bridge or a platform. Walk at it; the marker sounds from there" - so
over the hanging bridge. On another floor - the bridge fallen under the
player into the train tunnel - the trail is let go of for the objective,
which O reaches by the first lift. No way to a step is never traded for
the way out.

The way down from the control room is the ladder in the room south of
it, and getting onto it from the top failed three ways: led to it, the
climb faced its top and walked backward, away from it; come at from one
side, the player backed off against the railing beside its head; and the
way there goes under the rock, where the climb walked into the ceiling
standing. The climb now walks forward to where the ladder is got onto,
lines up with its middle before backing off, and crouches where the
ceiling is too low.

In game, with the test player from a save just after the abort: down
the ladder, through the moving door into the rocket room, the tunnel,
the stairs, the front doors' corridor, over the bridge, and the exit
objective met, in a minute from the front doors. Still open: past the
objective, the exit door and the vent to the outside.

## 0304-door-aside.patch

Past the rocket base's exit objective, the test player came at the exit
door by its edge: the way was looked along into the wall beside it,
"Facing the way" was said again and again, and never "A door: F opens
it". A door is now looked for straight on and then a little to either
side, 25 degrees each way. In game, from a save just after the exit
objective, at the door's edge: through it, up to the crawlspace, "The
way goes through something to break, 2 meters on"; T, "Breakable metal,
ahead, 2 meters. F turns you to it, to break it"; F and fire; O, "Way
out, 3 meters", and "Mission complete".

## 0305-radar-base.patch

The radar base, mission 3's third part. Its two objectives are met by the
script, not at numbered triggers - the radar when its control panel
breaks, the X-Aircraft entrance at a doorway the script watches - so the
level's trail never applied, and from the air duct at the start O faced
a wall for minutes.

- The trail, for a level that meets none of its objectives at a numbered
  trigger, goes from the start up to the numbered step nearest the
  objective on its own floor - a step whose box reaches the objective's
  height - and on from there as before. The radar is upstairs; the stairs
  up are at the eighth step.
- Something to break in the way of the guide is said, "In the way, ahead:
  something to break. Fire at it, and the way goes on through", not gone
  round: the duct's grate.
- The way may drop 232 units, not 200, when nothing else gets there: the
  game hurts a landing past 242. The duct past its grate ends a little
  over five metres up.
- An objective that is something to break is reached at its open face,
  in a straight line to it, not stood on: the radar control is set in a
  wall, its middle in the wall, and the way ended behind that wall. The
  player is aimed at a solid part of it, up or down as well - it is a
  frame of plates with a gap at its middle, and every shot at the middle
  went through.
- Dynamite first, where breaking the objective sets off a trap - a
  trigger_hurt that starts off, round it: the radar room burns two to
  eighteen seconds after the control breaks, killing at once, the door
  behind shut by then. With none carried, O leads to the dynamite the
  level lays out: "Its breaking sets the room it is in on fire: dynamite
  first, and you have none". With dynamite, the marker is reached at the
  nearest place outside the trap in a straight line to the control - the
  room's doorway, where the tester, who played it years ago, threw it:
  "aimed at it from outside its room ... do not go in ... Throw dynamite
  at it from here - 6, pressed until it says Dynamite". Thrown, the
  nearest place the blast cannot see, a few metres off, is chosen, the
  player turned to it and steered there while W is held: "Dynamite
  thrown. Take cover now, behind the wall behind right, 2 meters".
- Broken by gunfire instead, the player is turned back the way they came,
  by the steps they walked, and steered out while W is held.
- The marker for the way back is let go of on death.

In game, from the start: through the duct, the grate broken, the drop,
and the level's steps to the rooftops by the radar building - where
soldiers left standing by the test player's notarget block the doors.
From the rooftop: through the doors to the radar control. From the
doorway: dynamite thrown, cover taken, "Objective done: Locate and
destroy MVX-mk1 radar array", alive. O then leads to the second
objective, seven metres below, past the door the soldiers open after the
radar falls - not tried with soldiers in the test.


## 0306-air-base.patch

The air base ("assault"). The tester reported O circling them before the
elite paratroops came, and "Jump up" on a metal platform with nothing to
jump. Seen in game, and fixed:

- The hangar's metal stairs have open risers: the one line down at a
  square's middle fell between two treads, so each few steps were a
  ledge to jump. A small box at five places along the square finds a
  tread; a gap to leap must be one a player falls through, not a line.
- From the hangar floor a straight line ran under the stairs' upper
  flight to their top, floor flat all the way until the end, and the
  ping held the player against the stairs' side. A line whose floor
  rises faster than a stair is no longer straight ahead.
- At the top of the alley ladder the way went on to another ladder
  further off, and the guide climbed the one just come up back down,
  again and again: the circling. Only the way's own ladder is climbed.
- "Prep Kobra for launch" is met at three switches - the lift lever, the
  fuel lever, the crank that opens the hatch - six script events back,
  past the depth the script was followed; only the crank was found, and
  O led back to it after it was turned. Followed further for an
  objective, all three are its places. A switch pressed there that sets
  something near moving - a lever swung, the hatch - is done with; one
  that sets nothing moving (the fuel lever before the lift is up) is
  left with "Nothing moved yet: another part of this objective comes
  first ... O leads on, and back here after", until another part is
  done.
- A switch is led to on the floor in front of it, in F's reach - the
  lift lever is set in the top of a console, and the way was looked for
  up onto it - and reached there: "Marker reached, your next objective:
  Button, in reach. F uses it", turned to it.
- The last objective is the button beside the way out; one met at the
  way out was taken for met by leaving, and O led past it. A switch
  beside the way out is led to first. The way out, a strip across the
  doorway to "Kobra", is walked onto, not reached three metres short.
- The crank turns its own handle, a mover a hand's size, taken for a
  gate shut across the way: the player was sent back to the crank. A
  mover under 40 units every way is no gate.
- Past the second objective the trail led to a step on the catwalks
  seventeen metres off while the last button was seven, and the test
  player stood under the catwalks for ten minutes: an objective within
  sixteen metres and nearer than the trail's next step is gone to
  straight.

In game, from the first objective, God mode on and fighting as the test
player does: up the stairs and the ladders, the lift lever, the fuel
lever left for the crank, the crank, the fuel lever, "Objective done:
Prep Kobra for launch"; the last button, "Objective done: Capture Kobra
and fly to OSA airbase in Malta"; through the way out, and the ending
cutscene. The radar base's start led on as before.

## 0307-people-described-as-they-appear.patch

The tester heard new people in the cutscenes described after they had
spoken - the descriptions wait for a gap in the talking, and a character
who speaks at once was told of near the end of the scene - and the kinds
of enemy described only in the level after the cutscene that showed
them. They asked for both when they first appear.

- A cutscene line starting "@" is someone appearing: said first, at the
  first gap in the talking, ahead of the other lines waiting, and kept
  across a change of shot - not said over the dialogue: the tester said
  the cutscenes leave room between its lines. The people of the
  cutscenes are marked so: the guards and the doctor in the first
  dungeon, the officers of the first briefing, Jack coming in, Helga and
  her people at the church, the officers of the laboratories, the pilot
  and the guard at the dam, the Elite guard among the stones, the woman
  in red, the super soldier, the dead warriors and Heinrich.
- A kind of enemy the cutscene's camera first sees - in sight, ahead,
  within forty metres - has what it looks like said there, a moment into
  the shot, after its first line, at a gap in the talking, and is
  remembered as told, so the level does not tell it again.

In game: the first dungeon's cutscene said "A dungeon, from above", then
"Soldiers are German army men in field-grey uniforms...", then "Barred
cells. A guard walks past"; the church's said Helga, the scientist and
the Elite guard as it opened, then what Elite guards look like.

## 0308-enemies-by-name-and-outfit.patch

The tester asked to hear how the enemies look as a sighted player sees
them, called by the game's own names. One sentence for a kind could not
do it: the same kind is dressed differently from level to level - the
air base's soldiers in dark grey, the forest's in camouflage, the
village's in white.

- A soldier the game dresses as an officer ("officerss") is called
  Officer, and one dressed as a mechanic ("mechanic") Mechanic, wherever
  the guide names it.
- The air base's black guards are its six that come down by parachute
  ("trooper1" to "trooper6" in its script; the map has no other): called
  Paratrooper there - the tester knew them as paratroopers, parasutisti -
  and first told "Paratroopers are Black guards, SS men, who drop in by
  parachute. They are in a black uniform crossed with straps, and a red
  armband".
- What each outfit looks like is written from the outfits' own textures,
  by the game's names for the model and the outfit ("infantryss",
  "assault1"): "Soldiers here wear a smock of green and brown spotted
  camouflage", "Mechanics here wear brown zip-up overalls with a red
  armband", "Black guards here are in grey and white winter camouflage".
  Said the first time each outfit is met in a level, in play or in a
  cutscene, after the kind's own sentence when the kind is new - which no
  longer describes the clothes. Officers and mechanics have no kind
  sentence: their name and outfit say what they are.

In game: the first dungeon's cutscene said "Soldiers are German army
men ... Soldiers here wear a field-grey tunic with pouches on the belt";
the air base said "Mechanics here wear black zip-up overalls with a red
armband", then "... brown zip-up overalls ..." for the next outfit; at the drop,
"Paratrooper, ahead, 27 meters, 26 meters above you", and what
paratroopers are.

## 0309-soldiers-an-objective-counts.patch

The tester, at Kugelstadt (mission 4, part 1), could not find the
flamethrower soldier to fight: O led on toward the tank's next stop,
past the soldiers the level waits for. Three of its four objectives are
met by soldiers beaten, not at a place - six for "Eliminate panzergrenadier
team", nine for "Aid Kreisau Circle", the flamethrower man among them, and
the Panzerfaust gunner for "Escort the captured Panzer" - and the tank
moves on only as they fall.

- Which soldiers an objective counts is read from the level's scripts:
  each one whose death goes on, through the script's own triggers, to
  the line that meets the objective, with a count waited for on the way
  ("accum 0 abort_if_less_than 6"). Of all the game's levels only
  Kugelstadt has such objectives.
- The game's list of the enemies alive now gives each one's name in the
  script as well, so the guide knows which of them are counted.
- O, while any counted soldier is alive, says "Your next objective:
  Eliminate panzergrenadier team: soldiers to beat, 3 still alive. The
  nearest, Soldier, 21 meters, ahead", and leads to them; O again leads
  to where they are now. This comes before the level's way on, which
  still leads while none is in the level yet: walking it brings them in.
- The marker on them counts as reached only in sight of where they
  stand: one stood in the next room, three metres off through the wall.
  The way is worked out to their spot itself, and nothing on the ground
  there is offered to use. Once the last is beaten, O lets go of the
  marker on them and leads on.
- The level's way on no longer counts a step the script has not woken
  yet. At Kugelstadt the step that wakes once the second street is
  cleared lies across the way to it; walked through asleep, it was
  counted, and O skipped the three steps before it and led to the far
  end of the level.
- A Venom soldier carrying a flamethrower - Kugelstadt's - is first told
  as "Venom soldiers are big men in heavy armour, most with a Venom, a
  gun with spinning barrels that fires very fast. This one carries a
  flamethrower".

In game: from the start O led to the soldiers of the first street, one
by one, until "Objective done: Eliminate panzergrenadier team"; in the
second street to the Venom soldier with the flamethrower among the
rest, until "Objective done: Aid Kreisau Circle in safe defection of SWF
scientist"; then on to the Panzerfaust gunner, "Objective done: Escort
the captured Panzer safely to the SWF complex", "Objective done: Gain
access to SWF Complex", and out by the way out: "Mission complete".

## 0310-intro-fight-and-heinrich.patch

The tester found the intro movie's description thin: the hooded man
walking over the battlefield, the fight, and Heinrich and his sword were
told only in passing. Written again from the movie's own frames, each
line when its moment comes and short enough to end before the next, and
none over the movie's own speech:

- The hooded man among the broken pillars, a flame on top of his staff,
  then walking away over the rubble and the fallen.
- The fight: a soldier in a broad helmet swinging a pike at a giant in
  spiked black armour, the giant cutting the soldiers down, the knights
  marching up broken steps, one turning with a double-bladed axe, light
  from the hooded man's staff hurling them back, knights fallen.
- Heinrich stepping out from behind a fallen pillar - tall, long dark
  hair, spiked armour - and standing with his sword lowered, its glowing
  tip on the ground; after he speaks, swinging it at the hooded man, and
  lightning from the hooded man's hand striking him; the sword, knocked
  from his hand, lying glowing on the rock.
- The amulet the hooded man holds at the end, as the ground bursts.

In game: "cinematic wolfintro.RoQ" said all twenty-nine lines in turn,
then the main menu.

## 0311-objective-soldiers-said-further.patch

The tester heard nothing of Kugelstadt's Panzerfaust gunner, whom the
objective "Escort the captured Panzer safely to the SWF complex" needs
hit before he fires on the tank: he comes in 56 metres up the street,
and enemies are said from forty. An enemy an objective not met yet
counts beaten (0309) is now said in sight like any other - "Enemy
Soldier, ahead, 56 meters" - from a hundred metres. Which one he is
comes from the game's list of the living, by its nearest entry. The
narrator (src/accessibility/hud) takes, for each thing, how far it may
be said from past its kind's furthest band.

And U, with no enemy in sight while such a soldier is alive, no longer
says only "No enemy in sight" - which the tester heard as the tank's
crew called out the gunner, round a corner - but "No enemy in sight.
Your objective's soldiers still alive: 1. The nearest, Soldier, 56
meters, right, out of sight. Turned toward it. O leads there".

Checked: the narrator, given an enemy 56 metres off, says nothing as
before, and "Enemy Soldier, ahead, 56 meters" when he is one an
objective needs; in the game, Kugelstadt's first soldiers were known as
the first objective's, and U at the start said "No enemy in sight.
Your objective's soldiers still alive: 1. The nearest, Soldier, 40
meters, ahead left, 6 meters above you, out of sight. Turned toward
it. O leads there".

## 0312-round-script-movers.patch

The tester, through Kugelstadt's doors with the gunner to hit, was led
into walls: the way to him went down the street where the barricade's
blocks stand, which the way-finder, knowing the map's stone and not
what the script moves, did not see. At the level's start the same
blindness walked the test player into the tank ("Panzer a") for twenty
seconds.

- A script_mover the level makes solid (its "SOLID" flag), standing
  still and between knee and above head height, is gone round as
  furniture is: by its outline and a body's half width. Not a lift's
  floor (thin, or in a lift's shaft), nor anything moving.
- Kugelstadt's barbed wire, a script_mover without the flag, is walked
  through, as the player can.
- The level's script_movers are now kept from its entities whether or
  not anything names them.

Checked: from the doorway, the way to the gunner now goes round the
barricade block at the corner instead of through it; at the start, O
led past the tank to the first soldiers in eleven seconds, with no
"Panzer a" stall.

## 0313-mover-box-turned.patch

With 0312, the tester, through Kugelstadt's doors after picking up the
flamethrower, heard that no way was found, and was led back into the
room and round it. The box gone round for the tank was its model's box
as built, lying across: the script turns the tank to face up the
street, long that way and narrow across, but the unturned box filled
the street from side to side. The box is now the one round the model's
corners as the script has turned it (the mover's angles).

Checked: the tank faced east at the start, 25 degrees for its turret,
south in the second street and north up the gunner's street, each box
the turned one - up the gunner's street 136 units across, not 248; from
the doors, the way to the gunner was found each time, the tank standing
in that street.

## 0314-jumps-taken-short-cuts.patch

At Kugelstadt the tank is lost some 45 seconds after the second street
is cleared, unless its gunner, past the doors and 50 metres up the next
street, is hit. A test player following O, sprinting, reached the doors
in 50 seconds - 20 of them lost at the window on the way, "Run at it
with W, and press space at 1 meter", short or late each time - and the
tester, who as a sighted player jumped over things and had the time,
asked for the assist to match the game.

- A jump on the way is taken for the player as they walk at it, facing
  across, in their own mode as when the guide steers: the jump key is
  pressed at the edge. They hear "Jump up, ahead. O faces you across;
  then hold W, and the jump is taken for you at the edge", and at it
  "Jump here: keep holding W". The way is still theirs to walk.
- On foot, the way may now go up onto a ledge or over something low,
  as a sighted player goes; a leap across a gap, or a drop deeper than
  a step, still waits for a search with jumps let in.
- A jump now weighs as some ten metres of walking in the search
  (src/accessibility/navigation), not twenty: taken when it saves that
  much.

Checked: at Kugelstadt's window, walking at it in the player's own mode
(no steering), the jump was taken and the waypoint beyond reached; the
test player, sprinting, reached the doors 37 seconds after the second
street was cleared, against 50 before.

## 0315-grates-secrets-flamethrower-troopers.patch

Three things the tester met in mission 4.

- **The factory's sewer grates.** The level starts in the sewers, and
  each ladder out comes up under a metal grate that a bullet or two
  breaks. Climbing, the tester stopped under it, heard "Climb stopped",
  and could not get out. Held up under something to break, the climb
  now says "A grate is shut above you. Turned up at it: shoot it to
  break it, then F climbs on", and turns the player straight up at it
  from where they hang - at its middle, the view swung off the
  ladder's face and the player fell back into the water.
- **Secret areas on T.** With "T leads straight to secret areas" on,
  T lists every secret area not found yet, wherever it is, come across
  or not: the player chose to be told. Kugelstadt's, a floor above the
  street by the way out, is never come across from the street, and was
  not on T. Led there, its marker is reached only once stood in it -
  within a body's width, and on its floor, not under it: a thing walked
  onto now counts only within 48 units up or down.
- **Flamethrower troopers.** A Venom soldier carrying a flamethrower -
  Kugelstadt's and the factory's - is called a Flamethrower trooper,
  as the tester knew them, and is told of on its own - the tester met
  them before any Venom soldier: "Flamethrower troopers are Venom soldiers,
  big men in heavy armour, carrying a flamethrower instead of the Venom
  gun".

Checked: at the factory's start, O to the ladder, up it, the grate
said and faced, shot, F, and up out of the sewers onto the street; at
Kugelstadt's way out with the option on, T said "1 of 1, Secret area,
ahead, 16 meters. O leads there"; in its second street, "Enemy Flamethrower trooper, behind right, 11 meters", then what flamethrower troopers are and wear.

## 0316-kugelstadt-secret-jump.patch

Kugelstadt's secret area, by the way out, hangs over the fallen beam in
the street: the guides say to climb the beam to its top, where it
rests on a pillar, and jump. In the game, a standing jump on the beam's
top touches the secret's trigger. T's marker was the middle of that
trigger, in the air over the beam's lower part, and O led below it.

Now a secret reached this way has its own spot to jump from, set for
the level as the church's running jump is. On T it is "Secret area, by
a jump off the fallen beam"; O leads up onto the top of the beam, and
there says "Marker reached, the top of the fallen beam. Stand still and
press Space: the secret area is just above you".

Checked: from the street below, with the option on, T chose it, O led
up the stairs and the jumps onto the beam's top, "Marker reached" was
said there, and one press of Space said "You found a secret area, 1 of
1 secret areas".

## 0317-save-loaded-things-again.patch

The tester found Kugelstadt's secret, loaded a save from before it, and
T no longer listed the secret.

A save loaded on the same level restarts the level in place; the
accessibility mode's list of what is left was kept from before the
load, the secret in it marked found. And the game's own figures - the
secrets and objectives counted, which the list reads - kept what they
said before the load until the next secret or objective changed them.

Now a save loaded on the same level makes T's list again, as the level
is in the save, and the game sends its figures as soon as the save is
loaded. Should the figures come in after the list is made, fewer
secrets found than counted puts every secret back on the list.

Checked: at Kugelstadt, saved on the street, the secret found by the
jump on the fallen beam, the save loaded: T said "1 of 1, Secret area,
by a jump off the fallen beam, ahead left, 7 meters. O leads there".

## 0318-kugelstadt-beam-walk.patch

Led to the top of Kugelstadt's fallen beam (0316), the tester could not
get the secret: the way there was a run of jumps taken for them, and at
the top they did not know where to jump.

The beam is a hand wide. Walked onto at a slant, the test player went
under it; stood exactly at its foot and turned along it, W walks
straight up it to the pillar at its top. So it is now taken as the
church's running jump is: T lists "Secret area, up the fallen beam"; O
leads to near the beam's foot; there the mode turns the player to the
exact spot and stops them on it, then turns them up along the beam;
W held walks them up; and at the top it says "At the top of the beam,
against a pillar. Let go of W and stand still, then press Space: the
secret area is just above you".

While these steps run, nothing else turns the player or jumps for
them: the beam slopes like stairs, and the stairs' keeping turned the
player along "stairs bend right", which stopped the steps. "Marker
reached" for the start of such a way is said only on its floor, not
over it - it was said on the beam above its foot. The beam's spot of
0316 is gone.

Checked: from the street beside the beam, with the option on, T, O,
O: "Near the foot of the fallen beam ... Turned. Now hold W"; W: "At
the foot of the beam ... Turned. Now hold W"; W: "At the top of the
beam, against a pillar ..."; Space: "You found a secret area".

## 0319-kugelstadt-floor-above.patch

Above Kugelstadt's street, on a broken floor inside its secret area, lie
two boxes of 7.92 millimetre ammo and a health pack. The tester, at the
top of the fallen beam, chose them on T and heard there was no way:
there is none to walk. The guides say to climb the girder and "jump to
the floor ledges beyond", and the tester asked for the jumps a sighted
player makes, turning exactly as a mouse does.

Found by trying them in the game: from the beam's top a jump onto the
rim round the foot of the pillar it rests on; a sprint north along the
rim and a jump at its end onto the floor above; a short hop east over a
gap in that floor; and a walk round its edge, past a broken pillar, to
the health pack and over the ammo.

They follow the beam's walk (0318) as steps of their own, each as the
church's: the mode turns the player exactly while they stand, says
"Turned. Now hold W", and on W makes the sprint and the jump, or stops
them at the end of a walk. A jump landed short says so and is tried
again; a fall into the street ends the steps, and O leads back to the
beam's foot. At the beam's top the secret is still Space; W goes on.
The ammo or the health chosen on T leads up the beam the same way, or,
at its top already, straight into the jumps. At the end the way down is
said: a drop of 7 meters into the street from any edge, about 10 health.

Checked: from the street beside the beam, T, O, and W each time it was
asked for: up the beam, onto the rim ("You found a secret area"), onto
the floor above, over the gap, round the edge, "7.92mm, 24" twice, and
"Done: on the floor above the street". At the beam's top, T on the
ammo and O went straight into the jumps.

## 0320-exact-steering.patch

After the jumps up to Kugelstadt's floor above (0319), the tester asked
for the navigation assist to steer that way everywhere: as a sighted
player does with the mouse, and as the normal behaviour, with no
setting. They hold W the whole time they walk.

- **O's turns are exact.** Any turn O makes - to the way, to the opening
  nearest it while the way is looked for, across a jump - lands on the
  heading to a quarter of a degree, not within two. With W held, the
  walk waits while the turn is made (the back key is held against W for
  the player), and goes on by itself once it is done, "Turned" said: W
  is not let go of and pressed again.
- **Jumps on the way.** Coming to one, the player is turned exactly
  across it, the walk waiting; a long gap or a jump up is sprinted at;
  the jump is made at the edge; in the air the view is kept on where it
  lands, which carries the player that way; and the landing is said -
  "Landed", or short and back at the edge (walking on tries again), or
  missed and fallen. The way says it as "Jump up, ahead. Keep holding W:
  you are turned across it, and the jump is made for you".
- **Narrow ways.** On a beam, a plank or a rim - the floor falling away
  on both sides within a step, not walls - "Narrow: kept straight along
  it" is said, and the heading is held exactly along it, nothing else
  turning the player meanwhile.

Checked: walking with W held, O turned the test player, "Turned", and
the walk went on; on Kugelstadt's street the way's jumps up onto the
fallen beam were lined up, "Turned", made, and "Landed", one missed and
said so, and the way reached the beam's top; walked up the beam six
degrees off its line either way, the test player was kept on it to the
top; the church's secret jump still found its secret; and walks behind
O on the first prison level and the first village level ran without
trouble from it.

## 0321-no-way-explores.patch

In the factory the tester found O no longer leading on through new
areas: with no way found to the next objective, it said "No way found
to your next objective from here yet ... O tries again from wherever you
go" (0299) and turned to nothing, press after press. The way to the
objective is often behind a part not come across yet - in the factory's
sewers, up a ladder and through a grate.

Now, with no way to the next objective (or the way on), O leads on into
the nearest place not explored, as X lists them - "No way found to your
next objective from here yet. On to the nearest place not explored" -
or, with none from here, to the nearest way found anywhere and never
tried. Only with nothing left to explore is "No way found" all it says.
The objective is still what O tries first on the next press.

Checked: at the factory's start, O: "Your next objective: Obtain 'Venom
Gun' Project Book"; then "No way found to your next objective from here
yet. On to the nearest place not explored", "1 of 5, ladder up, behind,
3 meters. F climbs it", and "Marker reached, at the foot of the ladder
up".

## 0322-held-keys-let-go.patch

After the exact steering (0320) the tester could not walk forward at
all, wherever they were. While O turns a player holding W, the walk
waits by the back key held against W, under a key number no real key
has. Let go of only when the turn ends: had the level changed, or a
save loaded, during the turn, nothing ever let it go, W and the back key
cancelled out, and the player stood still in every level after; and a
climb, which has the mode's keys to itself, kept it from being let go
of until the climb ended.

Now the keys the mode holds for the player - that back key and its
sprint for the way's jumps - are let go of whenever a level starts and
whenever a save is loaded; the turn's own release runs before anything
else has the keys, a climb included; and a turn holds the walk at most
two and a half seconds from the first press of O, however often O is
pressed meanwhile. A cutscene or death, when none of the mode's key
frames run, lets it go too.

And the walk waits only for the most of a turn: within twenty degrees
of the heading it goes on, "Turned" said, and the last of the turn is
made walking - pressed often, O had held the tester still a second and
more each time. Across a jump the walk still waits for the whole turn:
reaching the edge half turned, the test player missed the jump.

Checked: the back key held by hand before the factory loaded, W walked
the test player forward from the start; with it held by hand during
play, W did not move them, as the tester found. In the factory, W held
and O pressed every two seconds: "Turned", the walk went on, and with W
let go the player stayed still; and W held, O, then F at the ladder
climbed it to the grate.

## 0323-paratroopers-flamethrower-troopers.patch

From the factory the tester reported three things.

- **Paratroopers.** The factory's thirteen black guards were called
  "Black guard"; the tester knew them, as at the air base, as
  paratroopers. The game's black guards are the same men on every
  level: all are "Paratrooper" now, told of once as "Paratroopers are
  SS men, the best of the German soldiers, tougher than the army men",
  and their outfit level by level. Only the air base says they drop in
  by parachute.
- **Flamethrower troopers, dead or afar.** A Venom soldier was called a
  flamethrower trooper only while seen holding the flamethrower; dead,
  his weapon gone, or named from afar by kind alone (the soldiers an
  objective counts), he was "Venom soldier" again. Kugelstadt's and the
  factory's script gives every one of them a flamethrower, so there they
  are flamethrower troopers whatever is seen.
- **Not described over the dead.** A kind's description waits two and a
  half seconds after the first sight, so the enemy's own line is heard
  first; one killed meanwhile was still described. It is dropped now,
  and said with the next one seen alive.

Checked: at the chateau, a black guard near: "2 enemies, nearest
Paratrooper, ahead, 3 meters", then "Paratroopers are SS men, the best
of the German soldiers, tougher than the army men. Paratroopers here are
in a black uniform crossed with straps, and a red armband".

## 0324-door-middle.patch

The tester, close to a door, could not tell where O turned them: "not
to the door, for sure". With a closed door on the way just ahead, O
said "Facing the way. A door: F opens it" and turned the player along
the way's own line past it - which, a step to one side of the door,
runs off its middle: by the factory's door at the stairs, from beside
its frame, 26 degrees off, into the frame.

Now O faces the middle of the door itself - where the doorway is once
it opens - whenever it is within 70 degrees of the way.

Checked: beside that door, a waypoint on its far side, O turned the
test player to a heading of -128 degrees, the bearing of the door's
middle; before, to -116, along the way's line into the frame.

## 0325-objective-item-on-furniture.patch

In the factory the tester could not tell whether the Venom project book
could be had at all. It lies on a desk, a little in from its edge: too
high to walk onto, too far in to take by walking up to the desk. O led
to the book itself, up on the desk where no one stands, said "Not
getting closer", and never "Marker reached".

An objective's item lying up on something is now led to from the floor
beside it: a point a step out from it, of eight ways round, a player
fits at, on a floor a body's height or so below it (not the top it lies
on), with nothing between the eyes there and the item. There the player
is turned to it, and told exactly where it is - what it lies on and how
high, as the tester asked: not "on top of something", which suits a
secret area's hidden things, but "on the table in front of you, 1 meter
up". What it lies on is the map's own name for it where it has one; a
top between two chests of drawers is a desk; and a flat top at a table's
height, the floor a step lower on two sides, is a table - the factory's
desk is plain wood to the map.

Checked: in the factory's office, O, W: "Marker reached, your next
objective: Venom Tech Manual, in reach, on the table in front of you, 1
meter up. Turned to it: F picks it up"; F: "Objective done: Obtain
'Venom Gun' Project Book".

## 0326-factory-book-way.patch

From where the factory's last paratroopers fight - where the tester
took the Panzerfaust - O did not bring them to the book: it went back
to ways explored before, again and again. Three things were found.

- **Three metres through a wall.** The way to a place counts as found
  within three metres of it. From the north it ran along the roof
  outside the book's office and ended there, three metres off through
  the office's wall: O led there and no closer - "Not getting closer" -
  then "No way found", and on to places not explored. The way to the
  floor beside an objective's item up on furniture (0325) now goes to
  that very spot: along the roof to its west end, through the corridor
  and into the office.
- **A run-up.** On the roofs the way jumps from one to the next.
  Turned at the edge and standing, the jump was made from a standstill
  and went straight up, three times. Now, at a jump's edge with no
  speed, the player is stepped back a little for a run-up (W let go of,
  the back key held, then W pressed again for them while it is still
  held), and the jump is made only walking at it.
- **The edge before a jump.** The edge guard stopped the player at the
  jump's own edge - a drop below it - and W again walked them off it
  with no jump, into the square below. Going at the way's jump, lined
  up for it, the edge is its take-off now, and no longer stopped at;
  never over a fall that kills.

- **T, with nothing left here.** T lists the things of the area the
  player is in; away from the book it said that all here was taken, and
  the tester did not know how to get to it. With an objective's thing to
  take elsewhere, T now adds it and that O leads there: "Everything found
  has been taken or used. X finds the doors out. Your next objective,
  Obtain 'Venom Gun' Project Book is 43 meters away: O leads there".

Checked: from the paratroopers' area in the north, O and W, F at the
ladder: two roof jumps landed, up the ladder, along the roof, through
the corridor: "Marker reached, your next objective: Venom Tech Manual,
in reach, on the table in front of you, 1 meter up"; F: "Objective
done". In a second run a roof jump fell short into the square below,
where the way finder has no way back up yet.

## 0327-objective-order.patch

In the factory O led past the level's first objective, "Infiltrate the
Kugelstadt weapons factory", straight to the second, the Venom Gun
project book, over the roofs. The level's script brings the paratroopers
in, and the Panzerfaust with them, once the factory is entered, so the
tester could no longer find them.

An objective that is an item to pick up came first whenever one was
left, whatever its place in the notebook. Now it is led to only once
every objective before it in the notebook is done; until then O leads to
the earlier one, as for any other objective. T's "Your next objective"
after "Everything found has been taken" names the same one O leads to.

Tested from the north of the factory: O named "Infiltrate the Kugelstadt
weapons factory", 9 metres, and led to its door; F at the door completed
it, and O then named the book.

## 0328-soldiers-way.patch

On every level, O took the tester round in circles: back the way they
had come, on to another place, and back again, with the objective ahead
all along. Where O's own way finder found no way to the objective - a
shut door it takes for a wall, a jump it cannot see - O sent the player
to the nearest place not explored, wherever that was; reached, O tried
the objective again, found no way again, and sent them to the next
nearest place, often back behind them.

- **The level's own map.** Every level carries the map its soldiers find
  their way by. The game is now asked for the way along it
  (`eta_aasway`, answered by the game module from a new bot library
  call, `AAS_RouteWaypoints`), and O leads along it twelve metres or so
  at a time, to "the way there", or to the foot of a ladder or a jump on
  it, where O's own finder takes over. Reached, O goes on by itself: its
  own way where it now finds one, else the next stretch.
- **Toward it, not just nearest.** Where the soldiers' map has no way
  either - in the factory it is cut at doors - O leads to the way not
  yet tried on the shortest way round to the objective: from here to
  the way, and on from it to the objective. Only with none of those
  left does it go to the nearest place not explored, as before.
- A stretch of the soldiers' way that O's own finder has no way to: O
  turns straight toward it, a door or a jump may be between.

Tested in the factory: from the yard, the soldiers' map gave the way to
"Infiltrate the Kugelstadt weapons factory", seven steps to its door.
From the yard it has no way to the book's office, so there O leads
toward the book by the ways not yet tried.

## 0329-factory-script-trail.patch

The tester asked how they were to get the factory's book at all. The
level's script, read from the map: at a trigger far to the east
(action12) it brings in the paratroopers - two of them with the
Panzerfaust - lowers a ladder by its lever five seconds later, and takes
away the invisible walls on the floor above that shut the way south to
the book's office. Up the ladder (action14 at its top) is the north
yard and the door to "Infiltrate the Kugelstadt weapons factory"; from
there the way goes south, where the walls were, into the office
(action13 at its doorway) and to the book.

- **The book by the level's trail.** An objective picked up, the book,
  was led to straight, never along the level's trail as every other
  objective is. Now the trail comes first for it too.
- **The ladder.** It is moved into place by the script, so neither O's
  way finder nor the soldiers' map knows it. O now leads to its foot
  first - from the paratroopers' gallery it is down to the floor below
  and round - where F climbs it; from the foot, on to its top.
- **The office after the ladder.** The level numbers the office's
  doorway 13 and the ladder's top 14, but they are walked the other way
  round. By number, O led from the paratroopers straight at the office,
  which has no way to it from there.
- With no way to the ladder's foot, O does as for the way on: the
  soldiers' map, or toward it - never off to the way out.

Checked in the factory: from the paratroopers' trigger O led to the
foot of the lowered ladder; at the foot, up to its top; there, on to
Infiltrate. O's own way finder has each leg: down to the ladder's foot,
from its top to the Infiltrate door, and from the door to the office.

## 0330-o-always-turns.patch

The tester, in the factory and before it on every level since the
turning was made exact (0320), went round in circles, and could not
reach "the new doorway" O led to, nor the weapons the paratroopers
dropped. A walk of the factory behind O, W held throughout, found why.

- **O did not turn.** Pressed on the way, O turns the player toward an
  opening in the way's direction. Where it found none - the way doubling
  back down a flight of stairs behind the player, or the player standing
  on the way's own point at the head of it - O turned nobody and only
  read the marker's report: "Turn left toward the marker, the way goes
  north-east, you are facing south-west". With W held the player walked
  on the wrong way, and heard "You were here a minute ago". O now turns
  the player along the way all the same: to its next point, or to the
  first of its points two metres on from where they stand, or, with
  nothing of the way left, toward the marker itself. In the walk after,
  the report was not heard again.
- **A new way with no way to it.** Exploring toward the objective
  (0328), a way not yet tried that turned out to have no way to it was
  chosen again and again, and on "no way" O sent the player to X's
  nearest place - back the way they came. It is now passed over, and O
  goes on to the next toward the objective.
- **The way's ladder from where it is said.** "Ladder here, the way
  goes down it: F climbs" is said up to three and a half metres off,
  but F only climbed a ladder within two, and said "Nothing to use
  within 15 meters". F now walks to the ladder the way takes and climbs
  it from where it is said.

## 0331-turns-as-in-enemy-territory.patch

The tester asked for the navigation assist to work as it does in the
Enemy Territory mode, which shares its way finding: there N turns the
player toward the way while they run on, and jumps are theirs.

- **The walk is not held back.** Since 0320 every turn of O's held the
  back key against W until the turn was all but done. Now the player
  walks on while the view turns, as with the Enemy Territory mode's N;
  the walk is held back only to line up a jump.
- **A direction, not a spot.** O turned the view toward a point a few
  steps on; walking while it turned, the player reached it and the
  direction swung round. The point is now carried far out along the
  direction it was in when O was pressed, as N's is (the Enemy
  Territory mode's 0130).
- **Fewer jumps.** A jump up now weighs in the way finder as two dozen
  squares of walking, some twenty metres, as it did before 0314 and as
  every other jump does (src/accessibility/navigation). At ten, the way
  took a jump wherever it saved ten metres; each one missed put the
  tester back down where they started. A jump on the way is still made
  for the player at its edge.

Checked: in the factory, from past the first grate, a walk behind O with
W held heard no "Turned" stop, never the marker's report in place of a
turn, and followed the level's trail down into the sewer toward its next
step, getting closer.

## 0332-o-names-the-next-stretch.patch

After the factory's paratroopers, the way to the lowered ladder runs
some ninety metres: south-east, down through two low passages, back
north, down a ramp past the machine gun room, and west. O said
"5 meters, then left" and no more, and the tester, after taking the
Panzerfaust, went round and round between the storage room and the
machine gun room.

O now says where the next turn leads, by name: "Facing the way. 4
meters, then left: south-east, going down, 5 meters", and with no turn
near, the stretch the player is on - "Ahead: east, 6 meters". The
stretch is told by its compass heading, whether it goes up or down, a
low passage to crouch through, a jump on it, a ladder it ends at, and
how far it runs before the way turns again.

Checked in the factory, from the paratroopers' gallery: O said the
stretch ahead, and at each turn on the way down the heading and
"going down" after it.

## 0333-factory-ladder-and-shifted-search.patch

The tester took down the factory's paratroopers and their Panzerfaust,
and still O never got them to "Infiltrate the Kugelstadt weapons
factory": it took them round between the storage room and the machine
gun room, and the weapons the other paratroopers dropped had no way to
them. Read from the level and walked, two things were found.

- **The ladder up was not known.** The way up to the north yard, where
  Infiltrate's door is and where those paratroopers fall, is one
  ladder in two pieces: a fixed one from mid height to the top, and a
  lower piece the lever lowers to meet it five seconds after action12.
  That piece is an invisible brush the game never sends to the client,
  so the mode could not feel it, the fixed piece ended in mid air and
  joined nothing, and no way went up there: O led round the floor below.
  The level's lowered ladder is now taken from its own script
  (eta_scriptLadders): once action12 is walked, the fixed ladder counts
  as reaching the floor, and the way goes up it. Ladders a script moves
  in that the client does see are felt down their face, and the links
  made again when they move. The climb takes the server's word that the
  player is on a ladder, as the client's own movement does not find the
  lowered piece.
- **No way found, from one spot and not the next.** The way finder's
  squares are laid out from where the search starts, and a ledge's edge
  falls between two of them from one standing place and on one from
  another: at the ladder's top the jump up onto the ledge on to the yard
  was found from one spot and not from another a hand's width off, and O
  said "No way found" and went exploring. With no way found every way,
  the search is now made once more with its squares half a square over.

Checked in the factory after action12: the way from the ladder's foot
goes up it; F there said "Climbing up, 8 meters" and "Top of the
ladder"; and from the top, following O, "Objective done: Infiltrate the
Kugelstadt weapons factory".

## 0334-factory-walked-to-infiltrate.patch

The tester asked how they were to succeed if the way from the factory's
paratroopers to Infiltrate had not been walked. It was then walked, from
the paratroopers' gallery after action12, again and again, and each
place it went wrong was fixed, until a walk led by the way reached
"Objective done: Infiltrate the Kugelstadt weapons factory" with no
"No way found" and no going round.

- **On foot, before any jump.** From the store room the way on foot
  through its two low passages was missed from some standing places,
  and a leap over a gap with a four metre drop beside it was led to
  instead. With no way on foot, the search is now made on foot once more
  with its squares half a square over (0333), and only then with jumps.
- **The pass and the ledge past the ladder, as links.** From the top of
  the lowered ladder the way goes through a narrow pass between a pillar
  and a drop and up onto a ledge: found from one standing place in
  sixteen. Both are now links from the level (eta_levelLinks), found
  from any square near them; from six places at the ladder's top the way
  to Infiltrate was then found every time.
- **The way's own ladder.** At the ladder's top the short ladder the way
  goes down stands a metre from the long one just come up; the nearest
  was taken, and the walk climbed back down. F and the walk guide now
  take the ladder the way goes by.
- **The ladder just climbed.** It was said at once - "Ladder down,
  behind, 1 meter. F climbs" - and F there went back down it. For twenty
  seconds after a climb that ladder is not said, and F does not climb
  it unless the way goes back down it.
- **No narrow holding.** The heading held along a narrow way (0320) took
  a walk at the ladder's top along a rim onto the rooftops, off the way.
  It is off, as in the Enemy Territory mode.

Checked in the factory after action12, from the paratroopers' gallery,
led by the way: the store room, both low passages, the machine gun room,
the foot of the lowered ladder, up it, the balcony, and "Objective done:
Infiltrate the Kugelstadt weapons factory".

## 0335-multiplayer-menus-spoken-and-started-from-the-campaign.patch

The tester found MULTIPLAYER in the campaign's menu closed the game: it
starts a multiplayer program the download did not have. The multiplayer
game is now built with the mode and shipped beside the campaign - in the
same folder on Windows, inside iowolfsp.app on the Mac - and MULTIPLAYER
starts it from the game's own folder, where Finder's starting folder
had left it looking elsewhere. Its menus are spoken as the campaign's
are, the first stage of the multiplayer mode; the match comes next.

- **The narration in the multiplayer ui** (MP/code/ui): the campaign's
  menu narration (0001 onwards) applied to the multiplayer menus, which
  share their ancestry, and the speech library linked into the
  multiplayer ui and cgame (MP/Makefile).
- **Arrows that keep the focus.** Every key gave the focus back to the
  control under the pointer, so Enter went to wherever the pointer was;
  now only the mouse's own buttons do. Left and Right step along a row,
  as in the campaign. The pointer, put on the control the arrows came
  to, could land on another under it - the server browser's Type - and
  the focus is kept on the one the arrows chose. Blank boxes and
  pictures with nothing to do are passed by.
- **The main menu in the order it is drawn.** MULTIPLAYER, listed last in
  the game's file, comes after SINGLE PLAYER.
- **The server browser.** Source and Game type are said with their
  values, and a change of either is said (the Source key now tells the
  menu it changed it). Each server is read with its name, map, how
  many players of how many, and its ping. JOIN SERVER, MULTIPLAYER SETUP
  and CREATE SERVER, a row of their own under the page, are put on each
  page after its own controls, as the campaign's Options have them.
  The pages' BACK, a blank button, is said as Back.
- **Host a Game.** The map list and every setting with its value.
- **The team screen.** It passes the keys on to the match; the arrows,
  Tab and Enter now stay its own. Its buttons are clear boxes over the
  words AXIS, ALLIES, SPECTATOR, SOLDIER and the rest, and are named by
  the words under them. What is picked is said - "Axis. Choose a
  class", "Soldier. Choose a weapon, or Spawning to join the fight" -
  and the weapons, pictures alone, by name.
- **F6, F7 and F8** repeat, read the screen and stop the speech, as in
  the campaign's menus.

A pure server turns away a client with changed modules, this one too:
hosting needs Pure Server off.

Checked with the game's own multiplayer files: the main menu, the server
browser with its source changed both ways, Host a Game read through to
ACCEPT, a hosted game on Beach Invasion, and the team screen - Axis,
Soldier, the MP 40, Thompson and Sten by name. From the campaign,
MULTIPLAYER started the multiplayer program and closed itself.

## 0336-multiplayer-match-spoken.patch

The second stage of the multiplayer mode: the match itself said, from
the multiplayer cgame's own part of the mode (MP/code/cgame/
cg_accessibility.c), through the same speech library as the menus.

- **Joining and spawning.** The team you are put on - "On the Axis
  team" - and, on spawning, the class, weapon and ammo: "Spawned.
  Soldier, MP40, 32, 64 more".
- **Dying.** "You are down. A medic can revive you. Reinforcements in
  N seconds", and the reinforcements counted down at ten and at three
  while you wait.
- **Health** said as it falls past each quarter, and as it comes back
  up by ten or more: a medic's pack, or being revived.
- **The weapon in hand** said on each change, with its ammo, and "Out
  of ammo" at its last round.
- **What the centre of the screen prints** - the objectives taken and
  lost, "You killed", the warmup - and **who killed you**, and the
  **chat**.
- **Keys that ask**, offered once on keys free in the stock
  multiplayer config: J where you are and how the match stands (the
  map, your team and class, health and weapon or the time to the
  reinforcements, the time left, the way you face), H health, I the
  weapon and ammo, N the way you face. V stays the quick messages and
  F1 the yes vote.
- **The team screen's page arrows**, pictures alone, are named by the
  page they turn to: "Next: classes", "Next: weapons", "Back to the
  teams".

Checked in a hosted game on Beach Invasion: Axis, Soldier with the
MP 40, CLOSE, "Spawned. Soldier, MP40, 32, 64 more"; J, H, I and N;
the pistol taken; /kill, "WolfPlayer killed himself", the team screen,
"Reinforcements in 3", and spawned again.

## 0337-things-below-you-picked-up-from-above.patch

In the train yard's store room the tester found the gold and the ammo,
was told they were there, and could not take the ammo. Two boxes of
7.92mm lie in a gap between crates, a metre below the crate tops; the
way to them could end on a crate, over the box. There "Marker reached,
7.92mm, in reach. F uses it" was said, and F answered "Too far to reach
from here: walk 1 meter closer" - and from the crate there was no closer
to walk to.

- **F's reach, counted as use counts it.** Use reaches 96 units from the
  eyes to anywhere on an item's box; F counted 88 to its base on the
  floor. It now counts to the item's middle, and from the crate top F
  takes the box below.
- **Below you, said.** T now says a thing lies below the floor you stand
  on, and how far down - "7.92mm, ahead, 1 meter, below you, 1 meter
  down. F picks it up from here if it is in reach; else step down
  beside it" - where it said "Walk onto it". F, out of reach of one
  below, says "Below you, 1 meter down: step down beside it" in place of
  "walk closer".

Checked in the train yard's store room: from the crate top over the
boxes, T said each was below, and F took the first ("7.92mm, 24"); led
to each box from the room's doorway, F on arrival took both. From the
floor, the grenades were said as before, "Walk onto it".

## 0338-multiplayer-objectives-and-things-lists.patch

The tester asked for the multiplayer mode to have what the Enemy
Territory mode has: a list of the objectives, and a list of things to
pick up, each turned to when chosen. On the same keys as there:

- **Backslash: the objective places.** Read from the map as it loads:
  the places the game itself names when you near them (trigger_
  objective_info - "the Sea Wall door", "the transmitter"), the
  documents, the flag to capture, and each side's spawn. Each press says
  the next - "1 of 7, the Sea Wall door, north-west, 36 meters, 15
  meters down" - and turns you to face it. Bound only where backslash
  was still the game's mouse look.
- **] and [: what lies about to pick up.** The packs, ammo and weapons
  dropped in the match, nearest first: "1 of 1, MP40, west, 6 meters.
  Walk onto it", and turned to. Bound only where the brackets were still
  the game's weapon steps; the number keys and the wheel change weapons.
- **Turned as a player turns:** the game's own turn keys held on made-up
  key numbers until the view is on it, as the campaign mode turns.
- **F7 in a match: the objectives** for your team, and which side holds
  each, from the game's own objective list.
- **J names where you are**, by the named places the team chat uses:
  "Near Upper Bunker".

Checked in a hosted game on Beach Invasion: backslash three times, the
Sea Wall door, the breach and the transmitter, N then "Facing
north-west"; an MP40 dropped and ] on it, "Facing south" toward it; F7
read the four objectives; J said "Near Upper Bunker".

## 0339-multiplayer-builds-on-the-mac.patch

The multiplayer game did not build for the Mac: zlib's branch for
classic Mac OS, which today's SDK takes too (it defines TARGET_OS_MAC),
redefined fdopen and broke stdio.h. As the campaign's zlib has had it,
the branch is kept to classic Mac OS.

## 0340-multiplayer-freetype-builds-on-the-mac.patch

The same for FreeType's own copy of zlib in the multiplayer game, as in
the campaign's: its classic Mac OS branches, taken by today's SDK, left
the type Byte undefined.


## 0341: secret areas said where you are; a picked-up item off T

In the train yard the tester heard secret areas named from rooms away -
a store room's, under the corridor they walked - came to them on T with
no way there, and in the store room could not pick up the grenades and
the ammunition T kept offering.

- **Secret areas where you are.** "T leads straight to secret areas"
  listed every secret area not found yet, wherever it was: asked for in
  Kugelstadt, whose secret, a floor above the street, is never come
  across from it. The tester wanted it there only. T now lists a secret
  area in the area the player stands in, on its floor, or near and in
  sight; on Kugelstadt (village1), from anywhere, as before. "A secret
  area is near" is said by the same rule, never through a floor or a
  wall from another room.
- **A picked-up item off T.** An item the map placed, not yet matched
  to the game's own, was kept on T while any item lay within 48 units.
  The store room's grenades, two packs of 7.92mm and a helmet lie closer
  than that, so each one taken stayed on T, "walk onto it", kept there
  by the one beside it. It is now kept only by the same item, where the
  map put it, not known already as another thing. The treasure count
  in that room had been inflated the same way.

Checked with the tester's own save in the train yard: from where it was
made, T listed the button and the glass, not the secret areas rooms
away; in the square the helmet, taken, left T; in the store room the
grenades and both packs of 7.92mm were taken and left T, which then had
the one health pack left.

## 0342: a switch pressed with F is no longer where O leads

At the end of the train yard the tester found the lift's button, chose
it with T and pressed it with F; the last objective was met. Asked the
way on, O turned them back to the button - "Facing toward Button for a
door", then "Marker reached, button for a door" - again and again, and
they went round in circles. A thing chosen with T stays chosen until O
takes it, and F had pressed the button without O ever being asked.

Now a switch pressed lets go of T's choice of it, of what O last led to
there, and of a marker on it (CG_AccessibilityChosenUsedAt). O then
leads on as if nothing were chosen: here, to the way out.

Checked with the tester's own save in the train yard: T, F on the lift's
button, then O said "Way out, 6 meters, ahead, south, 6 meters below
you", and O again "Facing the way. 4 meters, then right: north, 21
meters". Followed with O at each stretch's end, the walk went round and
down to the lift in four stretches, and the mission ended.

## 0343: a game hosted here lets its host in

Hosting from Create Server with Pure Server on, the tester's own game
was turned away: "Unpure client detected. Invalid .PK3 files
referenced!" A pure server accepts only the cgame and ui of mp_bin.pk3,
and the mode's are its own, loaded from beside the pk3s. ET: Legacy
packs its cgame into its own pk3, which the pure check counts, so it
never had this.

A server started by the mode's own client, not a dedicated one, now
sets sv_pure to 0 as it starts, and says so in the console. A pure
server elsewhere still turns the mode away, as it must; the guide says
to join one with Pure Server off.

Checked: hosting mp_beach with sv_pure 1, the console said "Pure Server
is off for a game hosted here", and the host came to "Choose your team,
class and weapon" rather than being disconnected.

## 0344: switches side by side, each its own

In the train yard's security office two buttons sit side by side, 32
units apart, each unlocking its own door: one beside the office, the
other some sixteen metres off. The tester heard locked doors said to
open "from the other side", got round to them, and could not open them.

The two buttons were taken for one, four times over:

- T's list merged things within 48 units: one "Button" was listed, and
  said pressed once either was. Two switches are now one only within 20
  units, and a press marks the switch pressed - by its entity, or the
  nearest - not every switch within 64.
- F's targets merged things of the same name within 128 units, meant for
  a door's two halves and a button with its trigger. Two switches, each
  its own entity, are now kept apart.
- A switch's door was looked up by the first switch within 48 units,
  not the nearest, so the second button read the first's door, open
  once pressed, and was left off F's targets. It is the nearest now,
  and a switch never pressed is offered whatever its door is said to be.
- F took the second button for the one just used, within 48 units.
  Another entity is now another thing; without one, 20 units.

A locked door whose switch is out of sight was said to open "from the
other side". The second door's switch is in the security office, this
side of it: it is now said to be out of sight from here.

Checked with the tester's own save in the security office: T listed
"2 switches", F pressed the first, T then offered the second, "ahead, 2
meters", and F pressed it; both were then said pressed.

## 0345: things to break shot from where they are seen

Breakable metal can burst as it breaks, and the tester, led up to such
things with T and O to break them, lost health each time and asked to
hit them from far away. An alarm box was already shot from wherever it
is seen; now any thing to break that a gun breaks is too.

- T, on a thing to break more than four metres off and in sight, says
  "F turns you to it, to shoot it from here" rather than "O leads
  there".
- F, with it chosen, turns precisely to it from where the player stands
  and says "Shoot it from here" (CG_AccessibilityThingsShootFromHere).
  Close by, F turns to it as before. One that needs explosives or
  dynamite is still led to, as a gun does nothing to it.

Checked in the train yard's security office: T said "Breakable glass,
behind, 8 meters. F turns you to it, to shoot it from here", and F
turned to it: "Breakable glass, behind, 8 meters. Shoot it from here".

## 0346: Pure Server lets the accessibility mode in, and says why

0343 switched Pure Server off for any game hosted from the mode's own
client. The tester asked instead for the pure check to treat the mode as
what a player who needs it needs, and to tell everyone that the rules of
the game are the same as they always were. That replaces 0343.

- The client of this build puts cl_accessibility 1 in its userinfo.
- A server of this build, finding a player's cgame and ui are not the
  pure ones, lets them in all the same when that player carries
  cl_accessibility, and says to everyone once a map: "<name> plays with
  the accessibility mode for blind players: it reads the game aloud. The
  rules of the game are the same for everyone." Everyone else is held
  to the pure check as before.
- sv_pureAccessibility (1 by default, saved) set to 0 holds the mode to
  the pure check like anything else.

A pure server of another build ignores the userinfo, and still turns the
mode away; the guide says so.

Checked: hosting mp_beach with sv_pure 1, the host came to "Choose your
team, class and weapon", and the console printed the line to everyone.

## 0347: a ladder painted on both faces is climbed from the face with room

Played through from the train yard's start, the way went up the 7 meter
ladder in the store room past the first objective - and F, from its
north face, said "Climbing up, 7 meters", then "Could not get onto the
ladder" or "Climb stopped", again and again. The ladder is painted on
every face and stands through the edge of the floor above, which
overhangs its north face: a body there meets that floor half way up. It
is climbed from its south face, through the doorway beside it. A player
stuck short of it, as the tester was, finds only doors locked from this
side.

Of a ladder's two faces, one with no room overhead for a climbing body
right up to the top - a box traced up the face - is no longer taken for
a climbed one when the other has room (ETA_LadderFaceRoom). The way's
foot and top are then set on the face that is climbed.

Checked in the train yard: from the north side of the store room's
ladder, F said "Climbing up, 7 meters", then "Top of the ladder", and
the player stood on the floor above.

## 0348: Pure Server lets open source games in, whatever the platform

The tester asked for friends to join with whatever RTCW they have:
every game built from the open source code - 64-bit, Mac, Linux - has
its cgame and ui as libraries of its own, never in mp_bin.pk3, which
holds only the original 32-bit Windows ones. Under the stock pure check
such a game names no pk3 for them, and is turned away like the mode was.

A server of this build now reads the cgame and ui checksums leniently:
none named, before the "@", or one that is not the pure one, marks the
game as having its own libraries, and the check goes on to its pk3s,
which must all be the server's as before. Such a game is let in while
sv_pureNativeModules (new, 1 by default, saved) is on; a player with the
accessibility mode also while sv_pureAccessibility is, and everyone is
told so, as in 0346. 0346's blanket pass for the mode is replaced: its
pk3s are now checked too.

Checked: a server of this build, dedicated, on mp_beach with sv_pure 1;
a plain 64-bit client built without the mode joined it and began
(ClientBegin) without being dropped. The mode's own client hosting with
sv_pure 1 came in, and the line to everyone was printed.

## 0349: a thing to break that explodes is said so

The train yard's sitting room has a small metal box, a func_explosive
with dmg 160: broken, it bursts and hurts whoever stands near. The
tester broke it up close and lost health for nothing; it is on no way.

A thing to break whose dmg is 50 or more, and which a gun breaks, is now
named "Breakable, explodes: shoot it from afar". Within four metres T
says "Too close: step back a few meters first, then F turns you to it,
to shoot it"; F turns to it from any distance, and within six metres
says "Too close: step back a few meters, then shoot it".

Checked in the train yard's sitting room, three metres from the box: T
and F said so.

## 0350: a lock followed to its door

The train yard's security office has two buttons, each firing a relay
that fires a target_lock on a door elsewhere. The mode followed relays
from switches to doors, not locks, so neither button was known to open
anything: T called them "Button", and O, with the way to the lift behind
those doors, never sent the tester to them. A target_lock is now
followed as a relay is: what fires it unlocks its door. The buttons are
"Button for a door", and the doors know their switches.

## 0351: a door's switch behind something to break

Led to the locked door beside the security office, O went for its
switch - "The door opens with a switch. Going to it" - and, getting no
nearer, gave up: "Its switch is out of reach from this side. Finding
another way". The switch is in the office, through the office's glass
from the corridor. Now, giving up, a thing to break between - one the
line to the switch meets, or one come across within eight metres and
nearer the switch than the player, not one that explodes - is said and
chosen: "Its switch is on the far side of Breakable glass, 2 meters,
behind right. Break it, then go through to the switch: F turns you to
it".

Checked with the tester's save, from the corridor outside the office:
O led to the locked door, then said so.

## 0352: multiplayer, aim by sound

The tester asked how a blind player could be helped to shoot in
multiplayer without it being cheating. The rule taken: what a sighted
player gets from the screen, and nothing more, with the aiming and the
firing left to the player.

- An enemy in front - within the screen's width and height, about 75
  metres, nothing between the eye and its chest - and in sight a moment
  (300 ms, as an eye takes it in) is heard as a short tone placed where
  it stands, so left and right are heard. Of several, the one nearest
  the crosshair.
- Six tones, rising as the crosshair nears it, every 120 to 720 ms, more
  often the nearer; a higher one, every 180 ms, when the line of the
  crosshair meets the enemy, or within two and a half degrees: fire.
- The tones are written once, as small wave files, to the home folder
  (sound/accessibility/), and the file system lets that folder be read
  under Pure Server: they are heard by their player alone, and change
  nothing the server checks.
- eta_aimSound (1, saved) 0 turns it off.

Checked with two players on mp_beach on a pure server of this build:
the mode's player on the Allies, a plain 64-bit client on the Axis three
metres off. Turned toward the Axis player, the tones came, rising; with
the crosshair on them, the higher tone.

## 0353 - Train yard: the steps that only bring guards in are not led to

action11 to action13 are three ways onto the warehouse floor, any one of
which wakes the same guards, and action14 is a guard upstairs past the
store room's ladder. Led to in turn, they took the player up the ladder
and down again, round and round. They are left off the level's steps.

Checked with a from-start playthrough driven by O, F and fire: it went
on past the warehouse to the office, which it had never reached.

## 0354 - F on a thing to break close by turns to it to shoot

Two metres from the train yard's office glass, F said only its name and
did not turn; the door buttons are behind that glass. A thing to break
in sight is now turned to from any distance, with "Shoot it from here"
(or, for one that explodes and is close, "Too close: step back").

Checked in the office: T chose the glass, F turned to it and said
"Shoot it from here"; shot, it broke, and T went on to the door's button.

## 0355 - Multiplayer: an Accessibility page in the menus

Accessibility now comes after Options in multiplayer's main menu and in
the menu Escape opens during a match. On it: Aim by sound, the game and
music volume, and the mode's keys (status, health, ammo, facing, the
objectives, the marker, the things to pick up, repeat, stop speech),
set as on the Controls page.

- The page and its two buttons are loose menu files the ui reads
  (ui/accessibility_mp.menu, ui/accessibility_mp_tabs.menu), packed in
  main/ui beside the game; the game's own menus are not changed, and a
  loose .menu is read under Pure Server, so nothing a server checks
  changes.
- The mode's commands join the bind table, so the page can show their
  keys and change them.
- eta_aimSound is registered by the ui too, so the page says Yes before
  any match has been played.

Checked: in the main menu and in a match on mp_beach, the page read
"Aim by sound, Yes", the volumes, and each key ("Health, H", "Stop
speech, F8"); Enter toggled Aim by sound, saved to the config; Escape
went back to the main menu, or in a match to the game.

## 0356 - Secret Weapons Facility cutscene: the place and who is there first, Deathshead named

The tester heard the opening cutscene out of order, and Deathshead was
missing. The people were keyed to the last shot, which is faded to
black, and their line was lost when the cutscene ended; nobody was named.

- The talking leaves one gap before it starts and one after it. The
  first now holds the place and who is there: "A concrete pen, a grey
  submarine moored. On the dock, Deathshead, bald and gaunt in a long
  black leather coat, talks with a major in goggles and a black
  uniform".
- The last holds the end: "Deathshead walks away, and the picture fades
  to black". A line for the shot playing now goes before what a kind of
  enemy looks like, which had taken that gap.
- Deathshead is named in the X-Labs cutscene too.

Checked by recording the cutscene's speech: the place and the people
first, Deathshead walking away next, then the soldiers' look, then
"Cutscene over".

## 0357 - Things to break by a secret area listed, and turned to where a shot hits them

The Secret Weapons Facility's first secret area is behind a wall with
five gas cylinders strapped in front of it: shot, they blow the wall
open, and bent bars are left that only a crouch gets under. T never
listed the cylinders.

- A secret area is never taken for a thing beside it: the cylinders,
  within a metre of the secret's mark, had been merged into it.
- A thing to break whose middle is hidden in a wall's outline is seen
  by its nearest part.
- F turns to a point on a thing to break that a shot hits: the
  cylinders' middle is a gap between two of them, and every shot went
  into the wall.
- A secret area whose way in is not found says "Its way in is hidden
  close by: something to break, or a gap low enough to crouch through".

Checked on the map: T listed "Breakable metal, ahead, 6 meters"; F
turned to it, the submachine gun blew the cylinders and the wall; with
C to crouch, O and W went under the bars, and "You found a secret
area, 1 of 4 secret areas".

## 0358 - X-Labs and Super Soldier cutscenes: who is there with the place, and how they end

The tester asked for these two as for the Secret Weapons Facility's:
the place, the people, then the end.

- X-Labs: the talking runs from the end of the first shot to the last
  with no gap, and the people's lines came late or never. The first
  shot's quiet now holds the hall, Deathshead (bald and gaunt, a monocle,
  a black leather coat with a red armband) and the bearded officer in a
  pale coat and black cap coming up to him; "The officer runs off, and
  Deathshead walks away through the laboratory" is said as it happens.
- Super Soldier: "Deathshead's voice fills the hall", Blazkowicz walking
  in, the steel door sliding open on a lit chamber, the super soldier
  standing there as it wakes, and it coming down the corridor toward
  you, in that order.
- A cutscene's own lines now go before what a kind of enemy looks like,
  from whichever shot: the Lopers' look had taken the X-Labs' ending.

Checked by recording each cutscene's speech, and the Secret Weapons
Facility's again: each in the order above, ending before "Cutscene
over".

## 0359 - Cutscene descriptions never said over the talking

The tester asked for no description heard over a character's voice.

- A character starting to speak stops a description still being said.
- A line is timed at the speech estimate's slow rate (60 ms a
  character) without its six-second cap, so a long one is known to be
  long.
- Lines are written to fit the gaps the talking leaves. More about the
  people than a gap holds is marked "~" and said after the cutscene, as
  is what each kind of enemy seen in it looks like: "Cutscene over.
  Deathshead is bald and gaunt, in a long black leather coat...".
- The super soldier's breathing as it wakes is no longer taken for
  talking: its ten seconds held back the line saying so.

Rewritten to their gaps:

- Secret Weapons Facility: "A submarine pen: Deathshead and a major"
  in the four seconds before the talking; "Deathshead walks away, and
  the picture fades to black" in the four after.
- X-Labs: the hall, Deathshead and the officer in the first shot's
  twelve quiet seconds; the officer running off and Deathshead leaving
  after the last words.
- Super Soldier: Deathshead talks from its first moment for twenty-eight
  seconds. "A steel door stands open: the super soldier wakes" in the
  gap after; "The super soldier, a giant in armour, steps out and comes
  toward you" in the last.

Checked by logging each character's voice and each line said, with
their times: in all three, every line ends before the next voice
starts, and none was cut.

## 0360 - O: with no way to the objective, the next opening toward it

The tester found O no longer took them on through the openings into new
areas: with no way of its own to the objective, O asked the level's
soldiers' map and led along it, and where that had no way either it
turned them straight at the objective. Going on through the openings
reaches the objective anyway. Asked which they wanted, they chose the
next opening toward it.

- With no way to the objective, O now leads to the next opening into a
  place not explored that lies on the shortest way round toward it, one
  area at a time: "No way found to your next objective from here yet.
  The way not yet tried toward it: Stairs up, ahead right, 24 meters. O
  leads there". The soldiers' map is asked only when no opening is left
  toward it.
- A stretch of the soldiers' way with no way along it goes on to such an
  opening too, never turning the player straight at the objective.

Checked with a train yard playthrough from its start, driven by O, W, F
and fire: it reached the warehouse objective as before, and four times
O led on through the next opening toward the lift where before it went
off to the nearest place not explored. The run then stopped at the
office's glass, as the last one did: the test player had only a knife.

## 0361 - A door locked still is not offered as a way not yet tried

Toward the train yard's lift, with no way of its own there, O led the
test player from one locked door to the next - "The way not yet tried
toward it: Locked door, behind left, 19 meters" - and they stood at the
last for the rest of the run. A locked door found as a way is now passed
over while its door is locked, by the door's state now: unlocked since,
by its switch, it is a way again.

Checked with a train yard run from the warehouse: O led on toward the
lift by a corridor, a ladder and a slope, and never to a locked door.

## 0362 - O at a drop just stopped at: the drop is the way

The train yard's way on goes down eight metres from a ledge, deeper than
the way-finder drops, as the landing hurts a little. Stopped at its edge
("Edge. Drop 8 meters. W again goes over"), O said "No way from here to
the level's way on, on another floor" and led off elsewhere. Stopped at
a drop in the last fifteen seconds, the level's way on below in the
direction faced, and the fall not one that kills, O now says "The way on
is down this drop, 8 meters: W again goes over. The landing hurts a
little", and keeps the marker on it.

## 0363 - The drop is the way, where O turns straight toward the way on too

At the train yard's eight-metre drop the test player heard the other
answer O gives near the way on: "No way found to the way on. Turned
straight toward it". With the drop just stopped at and the way on below
in the direction faced, that answer is now "The way on is down this
drop" too, by the same check as 0362.

## 0364 - A door's switch out of reach: the thing to break by it, further off, led round to

The train yard's door east of the security office opens from a button
inside the office, reached through the office's glass on its far side,
some twenty metres round. Coming to the door first, the glass was too
far to have been come across, and O said "Its switch is out of reach
from this side. Finding another way" and led back to the same door -
twenty times in one test run. The map's thing to break nearest the
switch, within twelve metres of it, is now chosen and led to: "Its
switch is behind breakable glass, 22 meters, left. O leads there: break
it, then go through to the switch". Not one that explodes, nor one that
only explosives break.

## 0365 - A door's switch through a broken window: led to the window

The office's glass broken, the guide still said the switch was behind
it ("Its switch is behind breakable glass"), and the walk to the button
went straight at it from the locked door beside the window, into the
wall, again and again. Once the thing to break by the switch has been
come across and is gone, the marker goes on the window itself: "Its
switch is through the broken window, 3 meters, ahead right. O leads
there; then on to the switch, and F presses it".

## 0366 - At the broken window, O turns through it to the switch

Led to the office's broken window and no further, the test player was
sent back to the window again and again. At the window, O now turns the
player through it to the switch, which W walks straight to: "The switch,
3 meters, through the window: walk through to it: F presses it there".

Checked in a train yard run from the start: O led round from the door
east of the office to the glass ("Its switch is behind breakable glass,
15 meters, behind"), F turned to it and it was shot out, and O then led
to the broken window ("Its switch is through the broken window").

## 0367 - A button behind a small door of its own: F opens the door, then presses the button

The train yard's lift button is in a panel whose small door slides up
when used and shuts after four seconds. F, with the door's mark in
view, opened it and pressed nothing; "Nothing moved yet" was said, and
the next F came after the door had shut, so the lift was never called.
A door F opens with a button, switch or lever just behind it is now
followed, once it is up, by the press on what is behind it: "A small
door covers a button: opening it, then pressing the button".

Checked at the lift panel: one F said that, and "Objective done: Locate
the primary lift and proceed to the SWF" followed.

## 0368 - O stays on the switch through a broken window until it is pressed

Turned through the train yard's office window to the button (0366), the
test player pressed O again before walking through, and O went back to
the objective and led away; back at the window it was turned to the
button again, round and round. For a minute after, and while within a
dozen metres, O now turns to that switch again until something is used
there: "The switch, 4 meters: through the window: walk through to it, F
presses it there", or once close, "in reach: F presses it".

## 0369 - A lift's car and its weight solid where they stand, for the way

The Secret Weapons Facility begins in a lift that comes down with the
player in it. The way to the U-boat pen was found as if the car and the
counterweight beside it were not there, down through the car's floor
into the shaft below, so O turned the player back into the car again
and again while its door, behind them, was the way out. A script's
solid mover too tall to be a barricade - a lift's car, its weight - now
blocks the way by its own brush where it stands still: walked in, not
through. A full test run then left the car by its door.

## 0370 - A door the game has locked is called locked, whatever its hint

The game gives a door that only the soldiers or the story open - "key"
-1 in the map - the crosshair hint of one that opens by hand. At the
Secret Weapons Facility the double door the soldiers come through, which
a trigger past it unlocks for good, was said as "Door, F opens it", and
F there did nothing. A door hint on a door the game reports locked is
now said "Locked door". Checked there: "Locked door".

## 0371 - O at a door only the soldiers open: wait by it, go through while it is open

The Secret Weapons Facility's way on goes through two doors the game
keeps locked ("key" -1) with no switch to them: soldiers come through
them from the far side. O said "A door: F opens it" and "A shut door is
the way out of here: F opens it" there, and a test player pressed F at
one nineteen times over. At a door the game reports locked with no
switch, O now says "A locked door: soldiers open it from the other side.
Wait by it, ready to fight, and go through while it is open". Checked
at the second door: said so, turned to it.

## 0372 - At a door only the soldiers open, O says to look round, not to wait

0371 told the player to wait by such a door, ready to fight. The tester
pointed out that a sighted player does not wait there but moves on and
looks round, and the soldiers come through in their own time. O now
says "Look round meanwhile: once it opens, the way goes through it".

## 0373 - Flat movers - shut hatches, trapdoors - are floor to the way

The way-finder looks for floor in the map's own brushes only. In the
Secret Weapons Facility a corridor in the south of the level runs over
two trapdoors - hatches on hinges with a four-metre drop below - so the
way could never cross them, shut or open, though the level's soldiers
walk over them; everything past them could not be reached. Found while
checking a self-test of that level run on the tester's Mac. Movers that
lie flat and are at rest are now floor where they are and as they are
turned: a hatch hanging open is still no floor. The self-test's single
route check also takes "open" now, and lists those floors. Checked:
across the hatches shut, the way goes straight over; hanging open, as at
the level's start until a switch shuts them, it does not.

## 0374 - To the switch that shuts trapdoors on the way, first

At the Secret Weapons Facility the way to the U-boat pens crosses two
trapdoors that drop open as the level starts; a lever in a guard booth
below them shuts them. With no way to the objective, O now looks for a
trapdoor hanging open whose switch is not pressed, and leads there:
"No way to your next objective yet: the way crosses trapdoors that hang
open. A switch shuts them, 50 meters, ahead. O again leads to it, and F
presses it there". With it:

- The no-way verdict is kept for half a minute for the same marker. The
  way is looked for again as the player walks, and meanwhile O faced the
  old way's end, a wall - "Facing the way" twenty times over.
- A switch is pressed from in front of it, at hand height, where a
  player has room to stand: the lever was seen through the booth's
  window from the corridor outside, and once from inside the booth's
  side wall.
- The place to press a switch from is reached on it, on its floor - not
  three metres off through a window.
- The booth's door stays locked until the two lopers next door are
  dead; when the switch itself has no way to it yet, O does not lead
  there again for a minute and a half, and sends the player round the
  level instead of between the switch and the way out.

Checked in short walks from saves: O leaves the rooms past the lift,
where it circled before, crosses the south of the level and leads to the
booth; there it says the door is locked and sends the player on.

## 0375 - A thing chosen behind a door a switch opens: to the switch first

At the Secret Weapons Facility the tester chose the Venom and O found no
way to it: the gun lies past a sliding double door that opens with a
button on the wall beside it. With no way to a chosen weapon, item or
place, O now looks for a shut door near it that a switch opens, and
leads to the switch: "The way to the Venom is through a door that opens
with a switch, 11 meters, left. O again leads to it, and F presses it
there. Once the door is open, choose the Venom again". Checked from the
corridor south of the door: led to the button, F opened the door, and
with the Venom chosen again O found the way, through a thing to break.

## 0376 - Deep water swum at its top; a ladder with its foot in the water joins it

The way-finder knew floors only. Over water deeper than a fall it found
no floor, so a player in the Secret Weapons Facility's U-boat pen had no
way anywhere: every search from there failed at once, and O said "No
way found" or nothing. Water deeper than the floor search reaches is
now swum across at its top, and a ladder whose foot is in deep water -
the pen's way up onto the dock - joins the water to the floor above it,
where before it "joined nothing". Checked: from the pen's water the way
swims to the ladder, climbs it and goes on along the dock. The level's
self-test with every door open: 211 ways found where 164 were, and
none failing outright, where 44 did.

## 0377 - A jump reaches a ledge as high as the game lets it

The way-finder took a jump to reach a ledge of 42 units, about a metre.
The game's jump lifts the feet about 45, and at its top the game steps
the player up 18 more onto what they push into (PM_StepSlideMove steps
up in the air once falling), so a ledge of about 60 is reached. An
ordinary crate, 48 high, was a wall to the way on every level: at the
Secret Weapons Facility the tester could not be led up onto the crate,
and from it the platform, on the way to the first loper. The jump's
lift is now 36, a ledge of 54. Self-test with every door open: the
Secret Weapons Facility as many ways found, 83 long detours where 94
were; the train yard 162 found where 158 were.

## 0378 - Crates and other things to break are floor while they stand

Things to break - crates above all, the usual thing to jump up onto on
the way to a ledge - are the game's own movers, not the map's stone.
The way took them for something in its way, but never for something to
stand on, so it never went up a crate onto a ledge or a platform. They
are now floor to the way, as 0373's flat movers are, while they stand
and wherever they are seen. Self-test with every door open on the
Secret Weapons Facility and the train yard: as many ways found as
before, none fewer.

## 0379 - Back on the way once the switch is pressed

Sent to a switch on the way to something else - the button of a door
before the Venom, the lever that shuts trapdoors before the objective -
the player had to choose where they were going again afterwards: T, the
Venom, O. What they were going to is now kept, and once the switch is
pressed O says "The switch is pressed. Back on the way to the Venom: O
leads there" and goes on. The objective is now also led to a door's
switch this way, not only a weapon, item or place. Checked: led to the
Venom door's button, F pressed it, and O went back on to the Venom.

## 0380 - O leads only to a switch there is a way to now

The tester, sent to the switch that shuts the Secret Weapons Facility's
trapdoors, heard "No way to the switch yet": it is in a guard booth that
stays locked until the lopers next door are dead. They asked that O
never send them to what cannot be reached. Before O names a switch to
go to first - one that shuts trapdoors, opens a door on the way, or
opens the way out - it now searches for a way there, at once, for at
most 0.4 seconds; with none, the switch is not spoken of, and O goes on
as it would without it, to the nearest place not explored. Checked: from
past the Secret Weapons Facility's lift, O says "No way found to your
next objective from here yet. On to the nearest place not explored", and
nothing of the locked booth's switch.

A check across five levels - the Secret Weapons Facility, the train
yard, the castle escape, the village and the dam - of where the
way-finder found no way and the level's own soldier map did found no
kind of move left that the way-finder lacks: what remains are doors and
scripted events, which the soldiers' map does not go through either.

## 0381 - Whether a switch can be got to, searched as O searches

0380's check of whether there is a way to a switch searched without
jumps and with only shallow drops, where O's own second search lets
both in: a switch only reached by a five-metre drop was taken for one
that cannot be got to. It now searches as that second search does; so
does the self-test's single route check.

At the Secret Weapons Facility the level's script was read for the
switch the tester knew was there: at the foot of the ladder shaft in
the middle of the level, a button (t108) opens the two sliding double
doors between the rooms past the lift and the way to the U-boat pens.
O now finds it for the objective, and leads to it from where there is a
way to it - from the lower floor beyond the soldiers' door; from the
rooms past the lift there is none, there or on the soldiers' own map.

## 0382 - Never a way under water

0376 swam deep water at its top, but water standing over the head on a
floor the way could reach was walked along the bottom: in the Secret
Weapons Facility the way to the U-boat pens went along the floor of a
flooded channel, and the test player drowned on it. Where the water is
over the eyes, the way now swims at its top if it has one within a
stretch above, and a passage under water with none is no way. Checked:
the way from the ladder shaft to the pens' side now keeps to the dry
floor; from the pen's water it still swims to the ladder and climbs
out. Self-test with every door open: 211 ways found, as before.

## 0383 - Short ways under water

0382 made a passage under water no way at all. The tester, who comes up
for air with the jump key, asked for short ones: a secret at the Secret
Weapons Facility is reached by swimming. A square with water over the
eyes is now let in again, each costing six squares' worth, so a way under
water is taken only where it is short or the only one. Checked: the way
from the ladder shaft to the U-boat pens' side still keeps to the dry
floor.

## 0384 - The locked door on the way, named, and where

With no way to where the player is going, O said "No way found" even
when a single locked door was all that was in between; the tester asked
to be told which door, and where. The way is now searched once more with
every door taken as open; if one is found, the first locked door on it
is named: "The way to the Venom is through a locked door, 9 meters,
right. Soldiers open it from the other side: look round meanwhile, and
come back when you hear them. Once it is open, O leads on through it" -
or, for a door the game does not keep for soldiers, "Something
elsewhere in the level opens it". Within 20 metres the player is turned
toward it; what they were going to is kept. Checked at the Secret
Weapons Facility from the store room by the guard booth.

## 0385 - A thing taken by touching it, reached on its own floor

The way's search counted itself at a place from anywhere within a
floor's height of it, 64 units. A thing taken by touching it - a weapon,
ammo, health - up on a crate 48 high was "reached" from the floor beside
the crate: the way never went up the crate, "Marker reached" was said at
its foot, and nothing was taken. At the Secret Weapons Facility the
tester, jumping for an MP40 up there alone, fell. The search can now be
told how far above or below counts (ETA_PathFinder_SetGoalHeight, in
src/accessibility/navigation), and for such a thing it is 32: on its
own floor. Checked by the store room over the guard booth: the way to a
thing on a crate there jumps onto the crate, and the test player, W
held, went up onto it - crouched, under the roof beams over it.

## 0386 - The locked door on the way, said once; then O leads round

0384 named the locked door on the way at every press of O, and led
nowhere: walked from the tester's own save at the Secret Weapons
Facility with the Venom chosen, the test player heard it forty times and
stood about the same rooms. It is now said once, and again only after a
minute or for another door; the presses between lead round the level to
the nearest place not explored, as before: "Soldiers open it from the
other side: O leads you round meanwhile, and back when you hear them".
Walked again from the same save: the door said once, then on into the
office, two corridors and two store rooms not seen before.

## 0387 - A locked door on the way: O leads to the spot that unlocks it

0384 and 0386 said a locked door on the way was opened by soldiers from
the other side. That was wrong: the tester, every soldier dead, was told
to wait for them. In the campaign a locked door is unlocked by the level
itself, most often by an unseen spot the player walks over beside the
door. That spot was already known for T's list. Now, when a locked door
is all that is in the way and there is a way to its spot, O names the
door and the spot and leads to the spot. Once the door is unlocked, O
says so and leads back on the way to what was chosen. When the spot has
no way to it yet, O says so and leads round meanwhile. A door nothing
unlocks is said to stay locked for good. The other half of a double
door now finds the spot kept under its first half. Walked from the
tester's save at the Secret Weapons Facility with the Venom chosen: the
locked double door on the way now names its spot, on its far side, with
no way to it from there yet, where before it spoke of soldiers.

## 0388 - A trail step inside something solid is passed by; the soldiers' door said rightly

- **The crane's step passed by.** The Secret Weapons Facility's store
  room has an ambush's trigger inside the load hanging from its crane,
  solid, three metres up. The level's trail led there as its next step:
  the test player, walked from the tester's save, was put up on a crate
  beside it and down again, round and round. A step whose box lies
  inside something solid, looked at once the player is near, is no
  longer a step of the trail.
- **The soldiers' door.** 0387 said of every locked door that a spot
  unlocks it. The double door the soldiers come through after the player
  is opened by them, and a spot past it unlocks it for good: a locked
  door a trigger_aidoor aims at is now said so - "Soldiers open it when
  they come through it. Once you are through, a spot past it, walked
  over, unlocks it for good".
- **Both halves of a double door.** The spot kept under one half of a
  double door was missed for the other; the half beside it is looked at
  too, by where the door stands in the world - a door turning on its
  hinge is built round its origin.

Walked from the tester's save by O alone: past the store room, where
before it went round the crane for twenty minutes.

## 0389 - One decision when there is no way: something to break, then what opens the locked door

- **Something to break first.** When O finds no way, it now looks for a
  way with the things that can be broken taken as gone. If one is all
  that is in the way, O says so and, when it is near, turns the player
  toward it: "Fire at it: a knife may not be enough. Once it breaks, O
  leads on through". The radar base begins in a low duct with a grate
  across it; O blamed a locked door a hundred metres back, and the
  tester stayed stuck in the duct. A knife did not break that grate.
- **A locked door: one decision.** What the level's script says opens
  the door is followed, in order: a spot walked over (O leads to it), a
  switch (O leads to it, F presses it), soldiers who come through (O
  leads to the door to wait there, ready to fight), enemies whose death
  opens it (O leads toward where they are). Otherwise it is said once a
  minute and O stays: never off exploring in circles. Once the door
  opens, O goes back on the way.
- **The right door.** With several locked doors on the way, the one
  that alone makes the way is chosen; searches run to the end, so the
  same question always gets the same answer.
- **Crouching held, not flipped.** The guide's crouch is held a moment
  past the way's last ask, and the crouch walking to a ladder a second,
  so the player no longer flips between standing and crouching under
  low ceilings near ladders.
- **accessibilityDoorPlan** prints what opens each locked door, for
  testing.

Walked by O alone in the tester's own setup (automatic steering off,
C pressed when asked): from the radar base's start the test player got
46 metres in, through the grate and the water, where before it never
left the duct.

## 0390 - Double doors as one door; a locked door's opener followed as a chain; past a corner, on along the way

- **Double doors.** The two halves of a double door are paired as the map
  is read. The way goes through the half that opens; F, at the half only
  soldiers open, turns to the half that opens; a door in front is opened
  before F turns to a thing chosen further on. At the Secret Weapons
  Facility the test player stood at a shut double door for half an hour.
- **A door that swings into the player** and stays shut: "step back a
  step, F, and wait a moment for it to open".
- **What opens a locked door, as a chain.** A spot behind another locked
  door, that door's opener; enemies to kill before soldiers to wait for;
  another door that alone makes a way and can be got open before a wait;
  the level's own trail before waiting at a soldiers' door; the trapdoor
  switch behind a locked door, that door first.
- **Past a corner already**, the way ahead clear: faced on along it, not
  back to the corner.

Not yet published: the Secret Weapons Facility's soldiers' double door,
past the office, still has no way found past it.

## 0391 - The route as the level is really played: recorded, and followed by O

- **Recording.** Slash starts recording the route and slash again saves
  it ("Recording the route" / "Route saved, N points"): where the player
  went, a point every metre and a bit, and each jump, crouch, stand,
  ladder and press of F. Written to eta_routes/<map>.route in the home
  path.
- **Following.** With a route for the level, O leads along it a few
  metres at a time, or to the next thing done on it if that comes
  sooner, and says it there: "Jump here, as recorded", "Crouch here, as
  recorded: C", "Ladder here, as recorded: F climbs", "F here, as
  recorded". Off the route, O leads back onto it; at its end O goes on
  as before. Where the way-finder sees no way along it - a jump it does
  not know - O faces it in a straight line.

Rules worked out from the map's objects missed the Secret Weapons
Facility's way on; what a player did is the route.

## 0392 - Test tool: where a player can get to

- **accessibilityNavSweep flood x y z** lists every square a player can
  get to from a place, jumps and drops let in ("ETAFLOOD x y z"). Two
  floods compared show where two parts of a level come nearest each
  other. It showed that the Secret Weapons Facility's west part is
  reached from the top of the crane's hanging crate in the store room,
  not through the soldiers' double door.

## 0393 - The climb onto the crane's crate at the Secret Weapons Facility

- O now leads the real way to the facility's west part: up the store
  room's crates, a jump onto the crate hanging from the crane, and a
  jump across to the walkway. The route search had missed it: the crane
  crate was not taken as a floor (its outline runs up its cable), standing
  on it was taken as inside it, the jump onto it was refused as through a
  locked door at feet height, and a jump could not land higher than where
  it started. A jump may now land up to about 1.4 metres higher.
- The way-finder (src/accessibility/navigation) now looks for a jump
  across where the next square drops more than 40 units, not 100.
- The door plan test tool (accessibilityDoorPlan) says each door's state
  now ("now:" open, shut or moving).

## 0394 - The Secret Weapons Facility's way over the crane's crate, led

- The crane's crate is a floor where it was last seen, or where the map
  puts it, when out of sight: from the corridor above the store room it
  was not among what the game sends, and the way up was not found.
- A jump lands a little to one side of a square's middle when not in
  it: the crate has its cable down the middle, with a body's width of
  room each side.
- Steps and jumps meet the movers that are floors, not only the map's
  walls: a step from the crates went through the crane's crate and fell
  to the floor beyond. A jump up is checked for locked doors and lift
  cars along its height, as a leap across already was.
- With no way to the objective, the level's trail comes first, before
  any door's opener, and before a level's first objective too: O led
  the test player to doors instead of up the crates.

## 0395 - Jumps onto small things aimed at their middle, without a run-up

- A jump's landing is the middle of what it lands on, or the nearest
  place to it with room to stand, not the way's own square: at the
  Secret Weapons Facility a square lay over the top crate of the store
  room's stack by a few centimetres, and the tester was faced and
  steered at the very edge, and fell.
- From or onto something narrower than 2.4 metres there is no step back
  for a run-up and no sprint: on a crate a metre wide the step back went
  off its far side. Up onto the next crate the jump is taken standing at
  its side; across a gap, walking at it.

## 0396 - Landed on something small, the walk stopped there

- After each jump up the store room's crates at the Secret Weapons
  Facility the test player, W held as told, walked on off the far side
  of a crate a metre wide. Landed from or onto something small - the
  way's jump, or the player's own - the walk is let go of there:
  "Landed, and stopped on it. W again goes on".

## 0397 - Crates are no stairs, a shutter is a window, a switch door leads to its switch

- A way up or down with a step higher than the game walks up is "Jump
  up" or "Drop down", not stairs: at the Secret Weapons Facility the
  store room's crates were "stairs down to a room" on X's list.
- A way goes through a door only where the door itself stands: a shutter
  raised open beside the walkway made walking the walkway "a door that
  opens with a switch, 5 metres ahead".
- A door whose bottom stands well above the floor on both sides is
  "window with a shutter, 1 meter up the wall, no way through".
- A new way through a door that opens with a switch says where its
  switch is, and O leads to the switch.

## 0398 - From the top crate onto the crane's crate and over to the walkway

- Right by a later step of the level's trail, with the next one far
  behind, the steps between are taken as done: from the tester's save
  on the store room's top crate O led fifty metres back to the trail's
  first step.
- The trail's next step up on something is reached on it, not beside
  it: the crane's crate was "at it" from the crate beside.
- On a crate, or anything small: the walk stops at any drop more than a
  step, unless the way's next point is ahead on this level; W pressed
  again does not take the player over the edge, as on a lift; and a
  jump is lined up only at its edge, so the way round the crane's cable
  is walked first.

## 0399 - A level's plan from its own map and script, followed by O

- A level's way as its script plays it - the places in order, the
  switches, the spots that unlock doors, the doors soldiers open -
  worked out from its map and AI script and shipped in
  sp_zaccessibility.pk3 as eta_plans/<map>.plan
  (release/rtcw/eta_plans). With no way to the objective yet, O leads by
  the plan's next step, before the trail and any door's opener: "Next,
  as the level goes: ...". A step is done when reached, or its door
  open; right by a later place, the steps before it are done. The Secret
  Weapons Facility's plan, to the U-boat pen, is the first.
- Against a mover the way keeps the player's own width: by the crane
  crate's cable it passed with no room to spare.
- Test tool: accessibilityNavSweep legdoors x y z - the shut doors
  between where the player stands and a place, for making plans.

## 0400 - The level's plan through both objectives

- The Secret Weapons Facility's plan goes on to the second objective.
  After the office, a switch north of its doorway opens the walkway's
  doors; back up by the stairs, not the crane; over the walkway's rail
  at its east end, its door opening only from the far side; and the
  papers' wall blown open by the barrel beside it.
- A door the level shuts as it starts (a trigger_always moves it) is
  told shut, not open: O led into the walkway's shut doors.
- Plan steps: break - a place to shoot from, done once the brush model
  the blast takes away is gone, with what to shoot after the text; at
  it, O aims the player at it. Steps are reached only up to the next
  door not open yet, and on a save the first later step nearby is the
  one - also from another floor. The plan leads still right by the
  objective while a door, switch or thing to shoot stands between.
- The edge guard lets the way's own drop off a crate through, and the
  drop O has just said; it stopped both, round and round.
- Test tool: accessibilityNavSweep flood x y z open - every door taken
  as open.


## 0401 - The way out where a player stands in it

- The way out is taken at standing height on its trigger's floor, not
  its middle: at the Secret Weapons Facility the way to it was found and
  then taken for not reaching it, "the way out is not open yet", and O
  went off exploring. Tested from the second objective to the end
  cutscene.

## 0402 - Where the enemies are, the level goes on

- A door that waits on enemies' deaths: O leads to the nearest of them
  alive, not to wait at the door. The tester, hunting the lopers that
  unlock the Secret Weapons Facility's office door, was sent back to it.
- With no way on found, before the places not explored: the nearest
  enemy alive with a way to it, within sixty metres.

## 0403 - The enemies a door further on waits on, close already

- Within 25 metres, on the same floor, O leads to the enemies the next
  door of the level's plan waits on, before the plan's places on the
  way to it. On the tester's save the lopers were seven metres off, and
  O sent them on west.

## 0404 - An enemy heard round a wall, and the loper's shock

- An enemy close by and out of sight is said "heard behind cover, not in
  sight"; U, with none in sight, says where the one heard is. The tester
  could not lock on to a loper said to be eight metres ahead: it was in
  the next room.
- A loper coming within eight metres is said, with its five-metre shock
  and leap and what to do; inside its reach, said again sharply. O,
  leading to a loper, stops eight metres short of it.

## 0405 - In sight, or heard: what a player there would know

- Every enemy announcement says whether the enemy is in sight or only
  heard: the facing line, the loper warnings, O's lead to an enemy, and
  an enemy appearing, coming closer or moving away. One heard round a
  wall is not said facing any way. The tester asked that what is said be
  what a player there sees.
- A heard loper bounding to and fro is said once, not every few seconds:
  closer and away at most every 12 seconds while it is out of sight (with
  src/accessibility/hud/hud_narrator.c), its warning again only after
  most of a minute away.

## 0406 - O says where it leads first; a close fight quieter

- Every line of O's starts with what it leads to - "Your next objective,
  47 meters", "The nearest enemy, 12 meters", "The way on, 6 meters" -
  then "Facing the way" and what is ahead. The tester heard "Facing
  toward", "Facing the opening nearest the way" and "Facing the way" in
  turn and could not tell where O was taking them.
- An enemy within three metres, when O would lead to it, is said right
  here: fight it, and O again once it is down. "The way out is not open
  yet" is said once, not twice.
- An enemy within eight metres in sight is said closer or moving away at
  most every six seconds (with src/accessibility/hud/hud_narrator.c): a
  soldier dodging about was said closer sixteen times in one fight.

## 0407 - A loper out of sight led round to, and stopped in sight

- 0404 led to eight metres short of a loper along the straight line to
  it. Round a wall, that point was on the player's own side: O said the
  marker was reached, and the tester never saw the loper. Out of sight,
  O now leads round to the loper itself, as before 0404, and stops the
  player - the marker taken away - as it comes into sight within eleven
  metres: "Loper in sight, 8 meters, ahead left. Stop here, and shoot it".
- An enemy down is no longer said "alert, searching".

## 0408 - Snowy ground in the winter levels

- The game's shared terrain surface is flagged grass, for its footsteps,
  in every level. In Norway, the mountain village (village1), the
  castle's escape (escape1) and the last fight (boss2) the terrain is
  drawn as snow - read off their terrain shaders. There the ground, the
  footing and the areas' names now say snow: the tester was told of
  "the grassy square" in deep winter.

## 0409 - The sea in Norway

- The tester heard the ocean along Norway's shore and, on the crates on
  the U-boat's quay, wondered whether it was a dock: the sea had no
  name. Where the level has a sea (Norway), the nearest open water
  within 20 metres is said once, standing, with where it lies, how far
  and how far down - "The sea, behind, west, 3 meters" - and again only
  after going past 35 metres and a minute.

## 0410 - The way on a big level: more room, and a way nearer is followed

- The way's search may hold 262144 squares, not 65536
  (src/accessibility/navigation/navigation_system.[ch]). Norway, one of
  the game's biggest levels, filled 65536 on the way to an objective two
  hundred metres off across open snow.
- A way whose end is thirty metres and more nearer the marker than the
  player is followed, to the nearest place it reaches, not taken for no
  way. Norway's objective is past doors only the soldiers open: every
  square was tried and none was its spot, so O said "No way found" and
  sent the tester exploring - a test player went down a drop into the
  sea - when the way found ran on across the level to the compound.

## 0411 - The soldiers' door beside a door nothing opens

- A locked door on the way that nothing the player does opens: a door
  the soldiers open in the same wall, within thirteen metres, is the one
  led to, to wait at. Norway's X-Labs compound has a great gate that
  opens for nothing and a small door beside it for the soldiers.

## 0412 - A long trigger's objective place: the lowest walkable ground along it

- An objective met crossing a long trigger - more than thirteen metres
  along - is placed on the lowest walkable ground inside it, not at the
  foot of its middle. Norway's first objective, crossing the X-Labs
  compound's face, had its place inside the mountain the compound is
  built into; now it is the snowy alley along the facade's top, where
  the objective is met. The way up to that alley is still to be found.

## 0413 - A long trigger's place: every floor down through it

- 0412 took the top floor along a long trigger only. Norway's compound
  face is crossed at ground level, by the west end of its gate; its top,
  the snowy alley along the facade, is walkable too. Every floor down
  through the trigger, with room to stand, is looked at now and the
  lowest taken: O led a test player from outside straight to it, and the
  objective was met.

## 0414 - On from an objective met; a switch's door done once open

- An objective met takes its marker away, and O sets the next. In Norway
  the compound was breached walking to its marker, a spot just behind
  the gate, and O went on toward it, "3 meters", keeping the tester
  there.
- Sent to a switch for a door on the way, O said "The door is open" at
  once: a door a switch works is never locked, and not locked was taken
  for open. Done now once it is open, or to be opened by hand.

## 0415 - Norway's ending: from the last hall to the exit

- Pressed against the truck in the last hall, the way search started
  where the only step was a jump onto the truck, and led over it; the
  jump fell short, round and round. The search now starts where a step
  can be walked, a hand's width off if need be, on the same floor.
- The fuel tank to shoot is known from the level's own data, sent by
  the game or not, and not mixed up with the rock behind it. Out of
  sight from the far end of the hall it was not known, and O sent the
  tester back two hundred metres to a "locked door".
- An objective to break is fired at from up to six metres back, in
  sight of it, and reached only there. Fired at from a step away, the
  tank's blast left the test player at 10 health.
- With the way ending at that spot, the ping follows the way to it,
  not straight at the tank through the wall; and a short way to a turn
  counts as the opening to face.
- A step blocked at every whole shift across is tried at the half
  shifts too, and a slanting piece of rubble with a flat piece under the
  body's middle is floor: the hole the tank blows is just wider than a
  body at one spot. Stepping up into so narrow a gap is a jump, lined
  up and made for the player. A jump gone on past its landing is
  "Landed", not "missed".

## 0416 - A door that unlocks as you walk up to it

- Norway's first cabin, the one with the secret area, has its door
  locked by the game, and a spot just inside it unlocks it as the
  player walks up. The door was taken as locked: O sent the tester down
  the ladder into the crawl space under the floor, round and round. A
  locked door whose unlocking spot is right in front of it, on the
  player's side, is now a way through, and O says "A locked door that
  unlocks as you walk up to it: walk on to it, then F opens it".

## 0417 - The route book

- The way O led was worked out by rules from the map's objects, made for
  Enemy Territory's open maps. In RTCW's levels - cabins, crawl spaces,
  ridges, doors opened by spots in front of them - those rules kept
  guessing wrong, and O circled. Now a level can have a route: the way
  through it, part by part, made from the game's own data and proven by
  playing it through with O, W, F and fire alone.
- A route is release/rtcw/eta_routes/<level>.route, shipped in
  sp_zaccessibility.pk3. Each line is a point, "x y z what" - walk,
  jump, crouch, stand, ladder or use - and "0 0 0 stageN" starts the
  part for when N of the level's objectives are done. O follows it on
  from the nearest point ahead, never back, and F at a "use" point
  presses the nearest button or door. A route recorded in the home path
  is used instead of the shipped one.
- Norway is the first: from the start, through the cabin and over the
  ridge to the compound, the breach, the fuel tank and the exit, played
  to "Mission complete" with O alone. The boss fights keep their own way.
- The way searches no longer freeze the game for a moment: their last
  answers are kept for a few seconds, and a way end already tried is not
  searched again at once. The steep-slope warning only stops you where
  the ground really drops away.

## 0418 - A press of F on the route is done once its switch moves

- In Norway the tester came down the mountain to the cabin that opens the
  gates. O said "F here, as recorded"; F missed the switch, but reaching
  the spot counted as pressing it. O led on to the gates, still shut, and
  from there found a way over the wall toward the town, never back to the
  cabin.
- Now a press of F on the route is done only once the thing it presses
  has moved: the switch pushed in, the door open. Until then O leads back
  to it, and there says "Not pressed yet. F here, facing it, as recorded"
  every ten seconds, turned to the switch. The way beyond waits on it.
- Tested in Norway from the foot of the mountain: with F pressed, through
  the gates and on west; with F never pressed, kept at the cabin's switch.

## 0419 - Multiplayer bots: Omni-bot

- Multiplayer can now be played against bots, with no one else online:
  Omni-bot's bots (github.com/jswigart/omni-bot, GPL), the ones Enemy
  Territory's No Quarter mode has, here for RTCW. The game's multiplayer
  module calls Omni-bot's library through its RTCW interface
  (g_rtcwbot_interface.cpp, with g_omnibot_compat.c for what iortcw's
  game lacks), and finds the library, its waypoints and its scripts in the
  omni-bot folder beside the game, or where omnibot_path says.
- "Bots in a match you host", on multiplayer's Accessibility page: none,
  2, 4 up to 16. As a hosted map starts, that many are added, one by one,
  and stay: Omni-bot's own minbots and maxbots count players from game
  events this port does not all send yet, and added too many, then kicked
  them. Kept in the config.
- The bots join both teams, choose classes, move on the map's waypoints
  and fight. Not yet: objectives - dynamite, the flag, doors - which need
  more of the game's events sent to them.
- Tested on Beach with a dedicated server: 4 and 6 bots joined and stayed,
  and killed each other with the Venom, the sniper rifle and rockets.

## 0420 - Multiplayer bots play the objectives

- The bots now hear what happens in a match, as in Omni-bot's own RTCW
  game, so each map's bot script sends them to its objectives: dynamite
  planted, armed, defused; an objective destroyed or blown; flags
  captured, reclaimed and neutralized; documents stolen and returned;
  doors opening and closing; the map's announcements; the round's end.
  And revives (a fallen teammate is a goal for a medic), health and ammo
  packs handed out, drowning, and a bot changing class killing itself
  just before it respawns.
- The objective events (dynamited, defused, destroyed, exploded) are
  raised as script events only for the bots: no map's script listens for
  them, so nothing else changes.
- An engineer finds the dynamite it dropped by the shot it fired, and arms
  it with the pliers.
- Tested on Beach with 10 bots: an Allied engineer planted and armed
  dynamite at the Sea Wall door and at the breach, both blew, and the
  Forward Bunker flag changed hands four times, each step followed by the
  map's bot script.

## 0421 - Multiplayer: the marker leads to the objective

Backslash in a match turned the player to the objective chosen, once,
in a straight line - into the wall between, on most maps. It now also
puts the marker on it, as the campaign's marker: its ping leads round
the walls, up the stairs and ladders, and the way is said as it comes -
"Stairs up, ahead right, 6 meters", "50 meters to marker", "Marker is
9 meters above you", "Getting closer".

- **The campaign's way-finder, the same file.** The multiplayer cgame
  builds SP/code/cgame/cg_accessibility_route.c itself, through
  MP/code/cgame/cg_accessibility_route_mp.c, so a fix to the way in
  one game is a fix in the other.
- **What it asks of the level, answered for a match**
  (MP/code/cgame/cg_accessibility_nav.c): the map's ladders, read
  from its file as the campaign reads them; its doors - a door with no
  name opens as a player walks up, one a script or a switch opens is a
  wall to the way until it stands open; and the marker's three pings,
  ahead, to the side and behind, written once to the home folder as the
  aim tones are, since the mode carries no sound into a pure game. The
  campaign's own knowledge of its levels - traps, lifts, secret jumps,
  its scripts - a match has none of.
- **Backspace takes the marker away**, as in the campaign; on the
  Accessibility page as "Take the marker away", and Backslash is now
  "Lead to the next objective".

Checked on Beach Invasion: as Axis from the bunker, Backslash, the Sea
Wall door, 37 meters; walked, "9 meters to marker", "Marker is 2
meters below you", "Stairs down, right". As Allies from the beach, a
way of 98 steps up the dunes to the Sea Wall door, and from the far
spawn one of 233; walked, "50 meters to marker", "Getting closer";
Backspace, "Marker removed". 3 ladders read, 2 joining two floors.

## 0422 - Norway: off the route, back by a way that exists

The tester, past the machine-gun nest at Ice Station Norway, climbed
down the ladder by the locked gate in the wall and went round in
circles there, a hundred times over, short of the cabin whose button
opens the gates. Off the recorded route, O led back to its nearest
point as the crow flies - up on the hill the route crosses, with no
way up from the foot of the ladder. O turned toward the hill, the way
there said "Way goes left", and each press of O began it again.

- **The next press of F first.** Far off the route, O leads to the
  next thing on it still to be done - the cabin's button - when there
  is a way there.
- **Else the nearest point there is a way to.** The route's points
  nearest first, a climb counted four times a drop, one every few
  metres; the first the way-finder reaches. The answer is kept while
  the player stays where it was asked, so O does not search again on
  every press.

- **Plainer words.** "The recorded route" is now "the route", "F
  here, as recorded" is "F here", and "the thing to press on the
  recorded route" is "the thing to press with F". The tester asked why
  O kept saying "recorded": it is how the route was made, nothing the
  player needs to hear.

Checked on Norway from the foot of that ladder, the first objective
done: O led west along the ground to the cabin, about 80 metres, "F
here" at its button, and on through the gates.

## 0423 - Norway: the ladder in the snow, and the way from the wall

From the top of Norway's wall by the locked gate, O found no way down at
all - "Facing the route in a straight line, 11 meters below you", over
and over - and the ladder down to the ground beside the gate was never
part of the way.

- **A ladder that goes on into the ground.** That ladder's brush runs
  about two metres under the snow. Its foot was looked for at the
  brush's own bottom, inside the ground, so the ladder joined nothing.
  The foot is now looked for higher up, where the ladder comes out of
  the ground; and a ladder's end with only crouching room over it
  counts too. Three more of Norway's ladders, buried the same way, now
  join their floors.
- **Back onto the route, toward the next thing to press.** Far off the
  route, O leads to the next press of F past the furthest point of the
  route the player has been on - the cabin's button - even out of sight,
  where whether it is pressed cannot be told; it was taken as pressed
  and passed over. Failing that, to the route's point with least to walk
  in all, back to the route and on along it, but never past that press
  of F: the way on lies through the gates it opens.

Checked on Norway from the top of the wall, the first objective done: O
led down the ladder, west along the ground to the cabin, "F here" at its
button, and on through the gates.

## 0424 - Multiplayer: who is near you, and where a hit came from

A match said what happened - spawning, dying, health, the weapon, the
objectives - but not who was about: an enemy in front was a tone to aim
by and nothing more, and a teammate down waited unheard. The match now
feeds the mode's awareness, the shared rules Enemy Territory's mode says
it by, with what a sighted player has:

- **Enemies**: in clear sight within the screen's width, or close enough
  to hear (about 12 metres) whichever way you face; never through a
  wall. "Enemy, ahead, 26 meters", "Enemy closer, ahead, 24 meters",
  "Enemy moving away", "Enemy out of sight, last seen ahead".
- **Teammates**: one down waiting for a medic, in sight - "Wounded
  teammate bot Razor, right, 14 meters" - and those close by: "3
  teammates, nearest bot ClayGolem, left, 10 meters". An enemy down, and
  what lies on the ground to pick up, within a few steps.
- **A hit**: health said as it falls now says where the shot came from,
  as the screen's edge shows it: "Health 66, hit from behind left".
- **Bots' names**: Omni-bot's "[BOT]" tag is said as the word "bot", in
  these lines, the kills and the chat.
- "Who is near you", Yes or No, on multiplayer's Accessibility page
  (eta_awareness, saved).

Checked on Beach Invasion with 10 bots, as Axis at the Sea Wall door:
"Enemy, ahead, 18 meters", "Health 74, hit from ahead", "Enemy moving
away, ahead, 29 meters", "killed by bot Gali's Thompson"; at the spawn,
"Teammate bot Hitnrun, ahead right, 7 meters".

## 0425 - Multiplayer: wounded teammates and dynamite on ] and [

] and [ named only what lay about to pick up. A medic had no way to
find a teammate down, nor an engineer the dynamite to arm or defuse. The
list is now of what there is to pick up or to use, nearest first, each
turned to as before:

- **A teammate down**, in sight: "Wounded bot Razor, right, 14 meters.
  Syringe in hand, walk up close and fire at them to revive" for a
  medic; "Waiting for a medic" for anyone else.
- **Dynamite**, in sight: whose, armed or not, and what to do -
  "Your team's dynamite, not armed, ahead, 3 meters. Pliers in hand,
  walk up close and fire at it to arm it" for an engineer; "Enemy
  dynamite, armed, south-west, 1 meter. An engineer defuses it"; "Your
  team's dynamite, armed. It will blow: keep away".
- On the Accessibility page the keys are "Next thing to pick up or use"
  and "Previous thing to pick up or use"; with nothing, "Nothing to
  pick up or use in sight".

Checked on Beach Invasion with 10 bots, as Axis at the Sea Wall door:
"1 of 3, Enemy dynamite, not armed, south-west, 1 meter. Not armed
yet", then after the Allied engineer's pliers "Enemy dynamite, armed,
south-west, 1 meter. An engineer defuses it".

## 0426 - X-Labs: electric barriers warned of, stopped at, and kept out of

X-Labs has six electric barriers across its corridors, each a field
that kills at once, most switched off and on by a lever on the wall.
O knew nothing of them: it led the tester into a live one, and they
died. Now:

- **Read from the level**: each barrier, the sparks that show it, and
  the lever that switches it. A barrier is live while its sparks are
  sent; seen from close by with none, it is off.
- **Warned of**: within six metres of a live one, "Electric barrier,
  live, 6 meters, ahead. It kills. Its lever, which switches it off, 10
  meters, behind".
- **Stopped at**: walking into a live one lets go of the walk keys -
  "Stopped: electric barrier, live, it kills" - every time, however
  often W is pressed.
- **Kept out of**: the way never goes through a live barrier. Where one
  is all that is in the way and its lever can be reached, O leads to
  the lever first and F pulls it; once the barrier goes off, "Electric
  barrier switched off, 4 meters, ahead. Safe to cross. O again for the
  way on". At the lever already, O says to wait for it, rather than
  lead back to it, where F would switch it on again.

Checked on X-Labs: all six barriers found, five with their levers (the
sixth's lever is broken in the level and never works). O no longer led
through the barrier by the first hall; the walk keys were let go at it
every time, and the warnings came with the lever's place.

## 0427 - A ladder just climbed stays quiet until walked away from

After a climb, the ladder just climbed was kept quiet for twenty
seconds, and F would not climb it back. At the top of X-Labs' first
ladder a fight held the test player there longer: "Ladder down, behind,
1 meter. F climbs" was said, and F took them back down, when the way
went on west round the balcony.

Now the ladder stays quiet, and F leaves it alone, until the player has
walked about four metres from it, however long they stay. Where the way
itself goes back down it, F still climbs it as before.

Checked on X-Labs: from the foot of the first ladder the test walk
climbed, fought at the top, and went on round the balcony without being
sent back down.

## 0428 - What no shot breaks is a wall to the way, not something to break

Where the only way was through something breakable, O led there and
said "The way goes through something to break". It took every breakable
the game sends as one the player can break. But a level's breakables
with no health are parts of a scene the level breaks itself: X-Labs'
metal door between the west room and the pit room is blown open by a
creature once the player comes by, and shooting it does nothing. O led
the test walk to it and told them to break it.

Now a breakable the level gives no health is a wall to the way, like
any other, until the level breaks it - then it is gone from the game
and the way goes through. Breakables the player can break are led
through as before. Most levels have such pieces, from 4 to 39 each.

Checked on X-Labs: from the start toward the pit room, O no longer said
the way goes through something to break at the metal door.

## 0429 - A way shut by a wall the level breaks itself, said so

With no way to the level's way on close by, on the same floor, O took
it for a way over something that moves and said: "the map shows no way
there, so it goes over something that moves, a bridge or a platform.
Walk at it". At X-Labs the way on was the pit room behind the metal door
a creature blows open later, and the test walk walked into the wall.

Now, where a wall the level breaks itself (a breakable with no health,
see 0428) stands between the player and the way on, or right by it:
"The way on, 6 meters, ahead, is shut for now: a wall the level breaks
itself stands between, and no shot breaks it. It opens as the level goes
on. On to your next objective" - and O leads on to the objective
instead. A bridge or platform with no such wall by it is said as before.

Checked on X-Labs: in front of the metal door, and from the west room
off to its side, O said the way was shut for now.

## 0430 - X-Labs: walls out of sight, the plan's order, ladders and doorways

Found walking X-Labs from its start by O alone, with the level's plan
(release/rtcw/eta_plans/xlabs.plan, rewritten to the order the level
really plays: the first rooms' soldiers beaten, the east barrier goes
off; east, up the north-east ladder, the cages, the scientist at the
glass; back down and round to the book).

- Walls the level breaks itself (0428) stand in the way even out of
  sight. The game only sends a piece while it is in sight, so from the
  corridor north of the central hall O planned straight through the
  metal door west of it. Now such a piece stands until it is seen gone;
  pieces the script keeps hidden at first are left out.
- The plan never skips past a step whose trigger the game has not used
  yet. X-Labs' way back comes down the corridor it set out from, and at
  the first step the plan jumped eleven steps on. A later step is also
  only taken as reached when it is in sight: the flooded room lies under
  the central hall.
- A ladder F led to is let go of once climbed. The marker stayed on it,
  and from the top O led back down to it, round and round.
- Whether there is a way: tried again with the search's squares half a
  square over, each way. The doorway to X-Labs' north-east ladder is
  little over a body wide, and from where the test walk stood O said "No
  way from here" and the walk stood there to the end.
- A plan's wait can be a wait by an electric barrier: done once the
  barrier is off. X-Labs' east barrier has no lever for the player; a
  soldier throws it once the first rooms' soldiers are down.
- "The way on is shut for now" (0429) only when there really is no way
  round.
- /accessibilityNavSweep route also prints the boxes the way is kept
  out of.

Checked: the X-Labs walk got past the east barrier and the creature
room to the north-east ladder; from the spot it stood, the way up is
now found. Crypt 1 and Crypt 2 behave the same on the build before
these changes (both stuck early in the fights), so not from these.
Not yet walked: from the cages on to the book.

## 0446: X-Labs after the book - the plan before the way out

- **O follows the level's plan before naming the way out.** With the
  book read, O named the way out, past the soldiers' door - locked, and
  opened only from its far side - and never the way on the plan gives.
- **The way on after the book, in the plan (release/rtcw/eta_plans/
  xlabs.plan).** The west barrier goes off, and the soldiers' door
  unlocks, only from the side the pools ladder comes up on, so the way
  on is under the water. It is reached by a ladder down from a small
  room south of the ground floor, past a railing at the east end of the
  upper floor that is jumped and dropped from; then a swim with two
  places to come up for air, through underwater doors (F opens them),
  and up the pools ladder. The grate west of the central hall, taken
  for the way down before, cannot be passed: it is clipped.

Checked leg by leg, each from the step before it: the railing to the
ground floor, the double doors and the ladder into the water; the dives
timed against the air (about 12 metres in 2 to 3 seconds); the
underwater doors opening; the climb out by the pools ladder; and from
the corridor before the great doors to "Mission complete".

## 0447 - multiplayer-gate-and-unbreakable-answers

The way-finder is one file for the campaign and multiplayer. Since the
X-Labs work it asks whether a step crosses a live electric gate and
whether a thing can never be broken by a shot; the campaign answered,
multiplayer did not, and the Mac build stopped there. Multiplayer now
answers "no" to both: its maps have no electric gates and no such
things.

Checked: both games build with undeclared functions treated as errors,
as the Mac compiler does.

## 0448 - route-read-whole

A level's route (eta_plans/<map>.plan) was read only to its 64th step.
X-Labs' route, with the proto soldier's doors and the secret area by the
water added, has 77: the pools ladder, the corridor before the great
doors, both levers and the level's end were never read, and O lost the
way after the secret area. Now up to 160 steps are read.

Checked: the game reads X-Labs' route as 77 steps; from the upper floor
after the book, O names the proto soldier's double doors as the next
step, and the test player walks to them and on.

## 0449 - swim-straight-at-the-step

Under water, when the level's next step was above or below the player
and the map had no walking way to it, O said "No way from here to the
level's way on, on another floor" and skipped on to the objective: the
map's ways are for walking, and a swim has none. Now O points straight
at the step and says how far, how far above or below, and to hold crouch
to dive or jump to rise.

Checked: in X-Labs' flooded rooms, O names "the way on, under the
water" with the depth, where it gave up before.

## 0450 - route-one-step-at-a-time

A level's route counted a step done whenever the player stood at any
later step's place, and every step before it with it. X-Labs' route
comes back along the upper floor after the proto soldier's doors, and
walking west to the doors the player passed the places of the way back:
O jumped past the doors and the soldier to the railing drop. Now only
the next step, or the one after it, is reached by standing there; a
save made far on is still caught up by the rule for that. The route
also has a step through the gap between the two flooded rooms, near the
top of the water, where the wall below closes the way.

Checked: from the upper floor's corridor, O names the soldier's double
doors, the proto soldier comes and is fought, then the rooms north, the
way back south, the railing drop, the ground floor and the corridor's
double doors, in order; from the pools ladder, the walk reaches the
level's end.

## 0451 - swim-not-jump

In X-Labs' flooded rooms the way rises to the top of the water where it
meets a ledge, and O took that for a jump on land: "Jump up... the jump
is made for you", and the jump taken for the player threw them out of
the water onto the dry floor beside it, off the way. Swimming, no jump
is said or taken now: a ledge in the water is swum up to. And every step
of the way that lies in the water - not only those far above or below -
is now "the way on, in the water, so far, that way, so far above or
below you: swim straight at it, hold jump to rise or crouch to dive",
where O had said "the map shows no way there, so it goes over something
that moves". The route has two more steps in the water: through the gap
between the flooded rooms near the top, where the wall below closes the
way, and along the south side of the second room before north up its
east arm to the air.

Checked: from the corner of the first flooded room, forward and jump
held take the player up and east along O's way through the gap; the
swimming test player reaches the gap.

## 0452 - swim-straight-through-clear-water

Swimming, O followed the map's walking ways to the route's next step:
from the corner of X-Labs' second flooded room it led back west, round
by the dry corridors, when the air was straight north up the room's
arm. Now, with clear water between the player and the step, O turns the
player straight at it, up or down. The route's shaft step is split in
two - along the bottom to right under the shaft, then straight up it -
and the step before the gap between the flooded rooms ends a metre
short of it, so the gap is met head on.

Checked: the swimming test player, holding forward and following O,
goes from the ladder down into the water through both flooded rooms,
up for air, down into the deep channel, up the shaft, through the
underwater doors and on north - steps 37 to 50 of the route in order.

## 0453 - no-route-catch-up-under-water

A level's route jumps ahead when the player is found far past the step
it expects - a save made further on, or another build. Deep under the
water that misfired: the next step, air high above, looked like another
floor, and X-Labs' route jumped past the pit beneath the central hall,
its breath skipped. Now the route does not jump ahead while the player
is in the water. In X-Labs' route, a step at the bottom by the mouth of
the channel north (from the air pocket, swimming straight at the
channel's far end hit its corner and drifted west into the deep room),
and the step through the underwater doors is reached only once clear of
their frame, with the breath straight above it (from in the doorway the
way up looked blocked, and O led round by the dry corridors).

Checked: the swimming test player, holding forward and following O,
goes from the air pocket down the channel, through the underwater doors
and straight up the pit beneath the central hall for air - steps 47 to
51 of the route in order.

## 0454 - swim-straight-to-the-breath

In the water, O's way on followed the walking route's next turn: in the
pit beneath X-Labs' central hall it led along the pit's floor and away,
under the air straight above. Now, with clear water between the player
and the level's next step, O swims you straight at the step; a step in
the air above the water - a breath - is aimed at just under the surface
below it. In X-Labs' route, a step at the top of the water round the
pit's central column, and the steps along the top kept inside the water.

Checked: the swimming test player, from the pit's floor beyond the
underwater doors, swims straight up for air, round the column at the top
of the water, down and west through the second underwater doors - steps
50 to 55 of the route in order.

## 0455 - swim-straight-whatever-the-walking-way

Under the water, with a walking way found, O followed it: from the pit
beneath X-Labs' west rooms it led along the floor into a corner, under
the air. Now, swimming, with clear water straight to the level's next
step, O turns you at it and says how far and how far up or down - at a
breath, just under the surface below the air - whatever the walking way.
And a breath step is never passed by: swimming by the step after it,
under the water, no longer counts the breath as taken. In X-Labs'
route: a step just inside the channel's mouth in the west pit's north
wall, one into the middle of the shaft under the air, the secret area's
step on the floor at the top of the ladder (surfacing in the shaft no
longer counts it), and no step back at the shaft's top.

Checked: the swimming test player swims from the channel up the middle
of the shaft for air, climbs the ladder into the secret area (the secret
found), comes back down the shaft and the channel, up for air in the
west pit, east through the underwater doors and on - steps 59 to 67 of
the route in order.

## 0456 - swim-past-doors-sills-and-ceiling-edges

Swimming at the level's next step, an underwater door shut across the
way counted as a wall: O fell back on the walking way, and in X-Labs'
second underwater doors that led off into a corner of the pit. Now a
door in the way is no block (swum up to, F opens it). And where a sill
or a ceiling's edge is in the way - the swimmer on the bottom caught the
doors' sill - O first turns you straight up or down as far as clears it:
"in the water. First straight up, 1 meter: swimming up: hold jump; then
O again". The check is made for a body of the swimmer's width, not a
point. In X-Labs' route: the steps before and past the second underwater
doors at the middle of the doors (two sliding halves, x 0 to 128), past
them a breath in the middle of the narrow opening in the ceiling, then a
dive back under the ceiling's edge and west.

Checked: the swimming test player swims from the pit beneath the
central hall through the second underwater doors, up into the narrow
opening for air, west to the ladder by the pools, up it, and on along
the corridors, the levers and the great doors to the entrance of the
gestation area, where the level ends - steps 69 to 84 in order.

## 0457 - swim-never-jump-cue-and-round-pillars

Under the water, with the straight line to the level's next step
blocked, O fell back on the walking way's "facing across the jump up":
nothing is jumped in the water, and from the bottom by X-Labs' second
underwater doors that cue turned the swimmer away north across the pit,
again and again. The jump cue is now never given in the water; the
walking way's own water directions take over. The turn made again a
moment after O, when its guess was off, now goes by the swim way first
as O does - it went by the walking way and undid O's turn. And besides
first up or down, a pillar in the way is now gone round to the side:
"in the water. First to the left, 1 meter: round what is in the way;
then O again".

Checked: from the pit beneath the central hall, twice, the swimming
test player goes through the second underwater doors, up into the
narrow opening for air, west to the ladder by the pools and out of the
water - in one run on to the entrance of the gestation area, where the
level ends. The test player's own fault found on the way: it obeyed an
old "dive" line instead of the swim line, and stayed on the bottom.

## 0458 - plan-fight-step-proto-soldier

X-Labs' proto soldier, woken on the upper floor when the player walks west
along it (the level's script: action7 alerts proto1), was only named in a
step that led to his double doors: reaching the doors, the plan went on,
and the tester - who wanted the whole level - was sent on to the water
and never met him. The level's script gives his death nothing to do, so
nothing else held the way. A plan step of a new kind, fight, names the
enemy after its text by his name in the level's script; O leads to him
wherever he is now (the level's list of enemies alive, by name, with
where each is), "Next, as the level goes: the proto soldier ... Where it
is now: a Proto soldier, N meters, ...", and the step is done once he is
dead. Not woken yet, it leads to where he waits. No catch-up - by a
trigger used up, or by a place far on - passes a fight not won. In
X-Labs' plan, after the doors at the south end of the upper floor:
fight at his post, proto1.

Found from the game data: the level's map and AI script read by
tools/level-plan (areas.py, doors.py), run on the project's own copy of
RTCW. Not yet played through in the game here: this session's machine
has no RTCW files.

## 0459 - plan-foes-kept-on-enemy-list-planinfo

The level's list of enemies alive (CS_ETA_ENEMIES, which a plan's fight
step reads to find its enemy) holds forty at most, and fewer when the
line runs out of room. X-Labs has more: its proto soldier, late among
them, was left off - O never found him, and the plan held at his post or
went on as if he were dead. The tester reached him once, after most of
the level was dead. Now the plan's fight steps name their enemies to the
game (eta_planFoes), and those come first on the list, whatever else is
left out.

And a console command for finding why O leads where it does:
eta_planinfo prints the plan's map, how many steps are done, where the
player is and whether in water, the next three steps (each with whether
the player is at it, and whether its trigger is still pending), a
fight's enemy (where he is now, or not on the list) and O's marker.

## 0460 - plan-trigger-gone-from-start-is-not-progress

A plan step's trigger used up counts the level as that far on, and the
steps up to it as done. Triggers already gone when the level comes up
were taken for a save loaded far on, and counted at once, from anywhere.
But some of a level's plan refs have no trigger from the very start:
X-Labs' corridor before the great doors and the gestation area's
entrance, when the level is loaded without its enemies (devmap, not
spmap or spdevmap). Walked that way, the plan jumped from the pools
ladder to the level's end - all its last steps done, nothing more to
lead to. In single player those triggers are there from the start, and
this changes nothing.

Now a trigger gone at the start, while a step before it still had its
own trigger then, is not taken as used: the level was not that far on.
Such a step is caught up only near it, as one used since the level
began. A save loaded far on, whose earlier triggers are used up too, is
caught up as before. eta_planinfo also shows each step's trigger as it
is now and as it was when the level came up.

## 0461 - plan-no-catch-up-over-a-dive

The plan catches up when the player is far from the next step, or on
another floor from it, and right by a later step: a save loaded far on.
A dive from the air down to the next step under the water is "another
floor", and X-Labs' plan comes back to the same air later. Walked in
single player, coming up into the west pit's air jumped the plan ten
steps on - the channel, the shaft and the secret area skipped, and O
led to the underwater doors east, back the way the player had come.

Now the catch-up does not run while the next step is under the water.

## 0462 - plan-walk-spares-foes-not-yet-woken

The walk test's `eta_killnear` (a cheat, for the test only) fells the
enemies near each step, as a player would beat them. It also felled
enemies the level keeps hidden until a trigger wakes them: in X-Labs the
proto soldier woken on the pools ladder was dead before he appeared, so
the walk never met him and his fight step could not be checked. It now
leaves an enemy that is still waiting to appear. Walked: he wakes as the
ladder is climbed, the plan sees him alive and leads to him, and the
step closes once he is down.

## 0463 - same-message-said-once

A message the game puts on the screen over and over is now said once,
and again only after five quiet seconds. Standing in X-Labs' exit before
every objective is done, "Objectives not complete" was said about twice
a second for as long as the player stood there. Walked: said once.

## 0464 - mission-figures-fresh

"Mission complete" read out stale figures: X-Labs walked to its end, both
objectives done, said "Objectives 1 of 2". The game sends its figures
when an objective was not yet met, a secret is found, or the crosshair is
on the exit - which a player who cannot see never aims. It now also sends
them when an objective is met and as the level ends, and the mode reads
them half a second on, once they have come in, in the form the game sends
them or the one its exit screen leaves them in (spaces for commas).
Walked: "Objectives 2 of 2".

## 0465 - o-never-holds-the-game-long

The tester, at X-Labs, found the game freezing as they used O. Where O
found no way to its marker, it worked out why: the way with every locked
door open, then each door alone, then whether the door's switch could be
reached - a search of up to three seconds each, all while the game stood
still. After a death the plan was far ahead (0466), and O held the game
for four to eight seconds at a time. All these searches together now get
0.7 seconds a frame; past that a search gives up at once, its answer not
known, and O says what it does know. The way O leads while you walk was
never affected: it searches a few milliseconds a frame.
Checked: the same place, the same O presses - 4 to 8 seconds before, at
most 0.7 now.

## 0466 - plan-back-after-a-load-or-death

After dying at X-Labs the game went back to the last save, and O went on
leading to where the plan had got to before - far ahead, through places
the level was not yet open for. The plan kept how far it had gone and
only ever went on. Now, as the level comes up - a save loaded, or
loaded again after a death - the plan goes back to the first step the
level shows not done: a trigger on the way still there and on, an
objective not met, an electric barrier still on, a wall not broken, or a
fight's enemy alive. Doors are no sign either way, as many shut again by
themselves; nor the step just reached, whose trigger a save made then
still shows. The triggers the save shows used then bring it on again,
as before, to where the save was made. (eta_planKeep 1 leaves it as it
is, for the walk checks, which start the level fresh at a later step.)
Checked: saved at X-Labs' cage room (step 6), played on to the broken
wall (step 12), loaded: the plan back to step 6, and O led on from the
cages.

## 0467 - where-the-air-is

The tester drowned at X-Labs on the swim to the secret area's shaft,
before the ladder. The game gives twelve seconds under water; the swim
from the pit beneath the west rooms to the air in the shaft is some 20
metres, five seconds at full speed, so every turn and hesitation counts,
and the mode said only "Air running out, 5 seconds" with no word of where
the air was.

- **Before each dive.** At a breath in the level's plan, with the way on
  under water, O adds how long the swim is: "Under water to the next
  air: 20 meters, 5 seconds at full speed, of the 12 you have. Breathe
  first, then swim straight on."
- **Where the air is.** Under water the warnings now come at 6 seconds
  left and at 3, and say the nearest air along the plan's way, on and
  back: "Air running out, 6 seconds. Air 8 meters back, 18 meters on."
- **Drowning.** "Drowning. Go up" is said again every 3 seconds, with
  where the air is, until you are out of the water or down.

Checked: from the breath in the pit beneath the west rooms, O said the
20-metre swim; held under, "Air running out, 6 seconds. Air 8 meters
back, 18 meters on", "3 seconds of air", and "Drowning. Go up" with the
same.

## 0468 - o-follows-the-plan-first

The tester said O "doesn't know what it's doing": it circled them, led
them to an electric switch they had no need to use, and to the secret
area's locked doors when the way on was through the other side. Each of
those came from a rule (gate levers, door openers, secret jumps, switch
leads, the nearest ladder) taking the lead before the level's plan, which
is built from the map and its script.

- **The plan comes first.** On a level that has a plan, O now leads to
  the plan's next step before any rule-made detour: "Next, as the level
  goes: east along the corridor to the barrier", then the way to it.
- **Rules no longer override it.** Gate levers, locked-door openers,
  secret jumps and switch leads stay quiet while O's marker is on the
  plan's next step, unless the plan itself names them.
- **Only your own picks beat the plan.** A choice made by the rules
  (the nearest ladder, "the way on", "the switch that...") no longer
  counts as yours; a place you chose from the list still does.
- **No way found.** When the way-finder has no route to the plan's step,
  O turns you straight toward it and says how far, and above or below,
  instead of picking another target.

Checked at X-Labs from six points along the level (start, the east
double doors, below the railing, the corridor going west, the proto
soldier, a shut door): each led by the plan. At the Secret Weapons
Facility, the doorway west and the office doorway were led by the plan.

## 0469 - more-air-and-the-surface-above

The tester kept drowning: the game gives twelve seconds under water, too
few to find the way or the surface by ear, and drowning then kills in
about ten more. X-Labs' flooded rooms alone take six dives.

- **More air.** The player now has 30 seconds under water before
  drowning (eta_air; Accessibility, Moving and aiming, "Air under
  water": 20, 30, 45 or 60 seconds, or 12 as the game has it). The AI
  keeps the game's twelve.
- **Warnings by it.** "Air running out" at half gone, then at 5 seconds
  left, then "Drowning. Go up" every 3 seconds.
- **The surface straight above.** With open water up to the air above
  the eyes, every warning says so first, in any level's water: "Air
  straight above, 3 meters: hold jump to rise". Else, as before, the air
  along the level's plan, on and back.

Checked at X-Labs, on the bottom under the shaft north of the hall,
god mode off: "Air running out, 15 seconds. Air straight above, 3
meters: hold jump to rise", "5 seconds of air" with the same, then
"Drowning" at 30 seconds and health falling from there.

## 0470 - swimming-never-blocked

The tester, drowning, heard "something in the way" and then that O could
find no way. Held still in the water - by a wall, a sill, the floor of
the pool - the walking guide and the way cue marked the spot ahead
blocked and looked for a way round it; but the map's ways are made for
walking, and under water there was none, so O found "no way" while the
air ran out.

- **Never blocked in the water.** Held while swimming, nothing is marked
  blocked and the way is kept: "Held in the water. Hold jump to swim up
  over it, or crouch to dive under it", or which way the way goes.
- **Water levels said once settled.** At the top of deep water the body
  bobs across the line, and X-Labs' shaft said "Deep water", "Shallow
  water" 73 times in 20 seconds, over the air warnings. A new level is
  now said once it has held for 0.8 seconds.

Checked at X-Labs, from the bottom under the shaft, O pressed and W held
with the guide on: the way to the shaft's air led, and no water level
said over and over (73 times before).

## 0471 - the-swim-steered

The tester: the air was not the trouble, the way O led through the
water was; and why crouch, swimming level? Under water the game swims
where the view points, up and down too. The mode turned the player once,
at O, then said "hold crouch" to dive or "hold jump" to rise; swimming
on, the line drifted, the walking ways O fell back on run along the
floor, and the swim ended against a wall.

- **The swim steered.** Swimming with W held, the view is kept on the
  way, round and up and down, a frame at a time: W alone swims it. No
  crouch, no jump. "Swimming: O steers you, up and down too. Keep
  holding W" is said once as the swim begins. Turning by hand, or
  letting go of W, gives the view back. Accessibility, Moving and
  aiming: "Steered while swimming: hold W" (eta_swimGuide) turns it off.
- **Where it steers.** The level's next step, straight, when the water
  is clear to it; else along at this depth to under it, or up or down
  to it first; else back to the step last done; else up, down or round
  what is in the way; and failing all of those, a swim searched for
  through the water on a 16-unit grid, best first, its corners swum at
  one after another. Where the level has no plan, O's marker.
- **The breath taken.** A step in the air over the water counts as
  reached a little under it; the swim now goes on up until the eyes are
  out before it dives again.
- **Doors opened.** An underwater door met on the way is opened as the
  walking guide opens one; "Door, F opens it" was said and the swimmer
  stayed at it.
- **What O says.** In the water O says "hold W, and O steers you there,
  up and down too" in place of crouch or jump.

Checked at X-Labs with W held and nothing else pressed: from the breath
at the pools down through the first underwater doors, up for air in the
shaft, on through the second doors, west along the low passage and up
for air in the pit beneath the central hall (an enemy soldier there took
the aim, as it should); and from that pit, past its column, dive,
through the west doors, up for air beneath the west rooms, along the
channel, up the shaft's ladder: "You found a secret area". No drowning
on the way.

## 0472 - the-secret-room-scene

The tester reached X-Labs' secret area and waited for the proto soldier
who kills the creature, the one that killed the scientist in the
corridor, and blasts the locked doors open; he never came. In the
level's script, coming up into the secret room wakes a scientist beyond
its locked south doors and a creature that hunts him down. Once he is
dead, a spot by the room's south wall wakes for the player (an
ai_trigger, "action10"), and as the creature walks off, two seconds
later, the script shuts it again. Standing on it in those two seconds
brings the proto soldier with a rocket launcher: he kills the creature
and blasts the doors. Off it, nothing comes, and the doors stay locked.

- **The spot counts with the player near.** When the level's script
  shuts a spot of the player's that is awake, and the player is in its
  room - within 512 units of it, on its floor - it fires as if stood
  on, a frame later (fired inside the script that shuts it, that
  script's next command would be skipped).
- **The plan.** X-Labs' plan went from the secret area straight back to
  the water. It now leads to the spot by the south wall ("wait there,
  and hold your fire"), then to the fight with the proto soldier, then
  back to the water as before. Shooting the creature first still stops
  the scene: the proto soldier is woken by the creature's own script.

Checked at X-Labs, the player left standing at the top of the secret
area's ladder, off the spot: the scientist killed, the spot fired by
the mode, the proto soldier came, shot the creature, fired at the doors
and blew them open (p2_boom), then came for the player.

## 0473 - the-foe-who-never-came

The tester's save was made after X-Labs' secret room scene had passed:
the scientist dead, the creature gone, the spot that brings the proto
soldier shut. From it, standing at the locked doors, nothing came, and
0472 could not help - the moment it catches was already over.

- **A fight's enemy who never came, woken.** At a fight step's place,
  its enemy not yet seen, the mode asks the game to wake him
  ("eta_wake NAME"), as the level's own script would have; the step
  holds six seconds for him to appear. The game wakes only one waiting
  to appear: never one already up, or dead.
- **X-Labs' plan.** The fight with the secret room's proto soldier is
  held at the spot by the south wall, where O leads; there, from such a
  save, he is woken and comes as the script brings him: he fires at the
  creature's body, blasts the doors, and comes in.

Checked at X-Labs: up into the secret room, then away into the water
while the scene played and its spot shut; back at the spot thirty-five
seconds on, the proto soldier was woken, blew the doors open (p2_boom)
and came in for the player.

## 0474 - fights-won-together

Walking X-Labs on from the secret room to the end of the level, the plan
stuck at the first great door: its two proto soldiers come through it
together, and fall together, while the plan is still on the first one's
fight. The second's fight had never looked at him while he was up, so
once he was down it took him for one not yet come, and led to his place
to wait for him - for good, once the player moved on.

- **Every fight ahead watched.** Each frame, every fight step still to
  come whose enemy is up now is marked as seen; once that enemy is down,
  its fight is won, whichever fight the plan was on when he fell.

Checked at X-Labs, walked by the plan with F pressed for real: from the
secret area ladder on - the proto soldier of the secret room woken and
fought, the swim back, the pools ladder, the Venom proto soldier, the
lever, the two proto soldiers through the first great door, the second
door's lever - to the entrance of the gestation area, the level's end.
Before, the plan held at the second proto soldier's fight to the end.

## 0475 - a-minute-of-air

On X-Labs' long swim back from the secret area to the pools, the tester
got stuck under the water and drowned with 30 seconds of air.

- **60 seconds of air** under water (eta_air), counted the same by the
  game and by the mode's warnings. The old default, 30, kept in a
  player's config, counts as the new one.

## 0476 - the-health-in-a-boss-fight

Against the Super Soldier the tester nearly won on the first try, but O
led them round him, to the level's objective past him, instead of to
the health packs about his lab. He hits for 24 at a time.

- **The Super Soldier is a boss** for O, as Helga and Heinrich are, once
  within sixty metres: O leads to him and again turns toward him.
- **Hurt in a boss fight, O leads to the health.** At 75 health or less,
  O leads to the nearest health pack or cabinet still there within forty
  metres, one close by the boss counted further off, and says where the
  boss is: "Hurt, 48 health: to the health, 15 meters, ahead right.
  Super soldier, 15 meters, ahead."
- **Said as the health falls.** At 75, 50 and 25, in a boss fight with
  health to go to: "Health 48. O leads to the health".
- **A crash fixed** in O's lead to the nearest enemy: built for Linux,
  the loop over its three tries lost its bound and ran on, and the game
  crashed some twenty seconds into the Super Soldier's level.

Checked in the Super Soldier's level from the walkway before his lab,
the cutscene played: O led to him, and hit down to 9 health, the mode
said "Health 9. O leads to the health" and O led to the pack on the
walkway, 15 metres off.

## 0477 - super-soldier-button-and-wall

In the Super Soldier level the tester could not leave the first room:
the way out is a great door raised by a button beside it, and O did not
lead there. The screen reader also talked without stop.

- **O leads to the button.** The level has a plan now
  (`release/rtcw/eta_plans/boss2.plan`): its one step is the button on
  the wall by the great door, at the north of the first room. O leads
  to it and F presses it; the door rises and a proto soldier comes
  through.
- **The step is done once the door has moved.** The great door is a
  scripted mover, not a door, so the game now reports each scripted
  mover as moved or not, by where it was built - on a loaded save too.
  Before, O sent the player back to the button after the door was open.
- **No repeated "Wall".** Walking into a wall said "Wall" over and over,
  119 and 254 times in two test runs. The same thing ahead is not said
  again within 15 seconds unless the player has moved more than about
  two metres; the bump sound still plays. In a test run of the first
  room it was said 5 times.

## 0478 - dam-plan-and-skip-ahead

The Bramburg Dam had no plan, and O's way-finding found no way from the
start to the first objective: the gorge north of the start is crossed by
no path a player can walk.

- **The Dam has a plan** (`release/rtcw/eta_plans/dam.plan`): along the
  cliff-top path, the low wall on the gorge side kept on the right; down
  the ladder in a gap of the wall to a wooden walkway; along the walkway
  and west over the plank, keeping to its middle; down the ladder in the
  small room to the gorge floor; through the tunnel; the fuel tank by the
  wall shot from behind, so it flies at the locked door to the lift and
  blows it open; onto the lift, the button pressed from on it, and up to
  the top of the dam. After that O goes by the level's objectives.
- **The plan only skips ahead to a step O has a way to.** When the next
  step is far, the plan jumps to a later one close by and in sight. At
  the Dam the cliff-top path is seen over its low wall from the rocks
  beside it; the plan jumped to it, O led north on the wrong side of the
  wall, and the test player slid off the rocks into the gorge. A later
  step now counts only when O has a way to it.
- **Aimed at once at a place to shoot from.** Reaching the place the
  plan shoots from, O said "Marker reached, the way on" and the test
  player walked on past it before the next O. Now the player is turned
  to what to shoot there and hears "Stand still: aimed at it. Shoot it
  now".
- **Found in test runs, kept in mind:** the drops beside the gorge
  walkway fall into a pit that kills even in god mode; the plan keeps to
  the walkway's middle and the edge guard stops the player at its
  edges. Once the alarm sounds the door to the lift locks; the fuel tank
  opens it either way.

## 0479 - dam-end-switch-aim

The second half of the Bramburg Dam, from the top of the dam to the
road to Paderborn, and the switch at its end.

- **The Dam's plan goes on to the end**
  (`release/rtcw/eta_plans/dam.plan`): along the top of the dam and the
  far bank to the building with the radios; up its stairs to the walkway
  and the ladder into the air vent; crouched along the vent, staying put
  near its end while a soldier below fires a rocket that blows it open;
  down into the turbine room; and, at the far end, through the door to
  the west to the switch that marks the road found, then north onto the
  road, where the level ends.
- **A press step can aim at what to press.** The end switch is a small
  one on a wall beside a door. Facing the way, F opened the door, and O,
  which counted the switch as reached from the other side of that wall,
  kept sending the player back to it. A press step may now give, after
  its text, the point to press, like a break step's point to shoot: on
  arrival the player is turned to it and hears "Stand still: aimed at
  it. F presses it".

## 0480 - pressed-button-counts

- **A pressed button counts as moved.** A plan's press step is done once
  what it presses has moved, but only scripted movers were watched. The
  Bramburg Dam's end switch is a plain button: pressed, it stayed in,
  the objective was met, and still the plan's step was not done, so O
  sent the player back to the switch instead of on to the road out. A
  button now counts as moved once it is pressed in. With this the whole
  Dam was played through in one run from its start: over the gorge, up
  the lift, along the dam, through the vent and the turbine room, to the
  switch and onto the road to Paderborn, where the next level loads.

## 0481 - notebook-objectives

- **Objectives in the notebook's words.** In Paderborn village the
  briefing page names three objectives, the five officers as one, but
  the game counts seven: each officer, the alarm, the chateau. Read
  against the three, the second officer felled was announced as "Gain
  access to Chateau Schufstaffel" done. Where the notebook lists a map's
  objectives one line each under its "Mission objectives" heading, as it
  does for the village, those lines are used: "Eliminate Major
  Hochstedder" and the rest, each said as it is done. The notebook's
  file closes more blocks than it opens, so it is read item by item.

## 0482 - killnear-in-sight

- **The test helper fells only enemies in sight.** `eta_killnear`, used
  by the play tests to stand in for winning a fight, felled every enemy
  within 20 metres, through walls too. In the village it felled the
  guard by the gate while the player was underground, and his death sends
  the alarm guards running: a mission failed that no player would fail.
  Only enemies in a clear line from the player's eyes fall now.

## 0483 - dead-alarm-box-gone

- **A shot-out alarm box counts as gone.** A plan's break step is done
  once what it breaks is gone from the level. Shot dead, an alarm box
  stays where it was, broken, so Paderborn village's step at the first
  alarm box was never done and O kept the player in front of it. A dead
  alarm box now counts as gone.

## 0484 - mp-plan-aim-stand-ins

- **The Mac build again.** The multiplayer game builds the campaign's
  way-finder too, but has no level plans. 0478 and 0479 had the
  way-finder ask the plan what to aim at, and the Mac's compiler refuses
  a call to a function the multiplayer game never declares. Multiplayer
  now has stand-ins that say there is nothing to aim at.

## 0485 - plan-ledges-and-drops

- **A tight step is reached where the plan says.** O said "Marker
  reached" within 32 units of a plan's step, but a step on a narrow ledge
  can ask for 16: in Chateau Schufstaffel's dining room O said it a metre
  short of the corner, the plan still waited, and O went round again. A
  plan's step now counts as reached only once the plan counts it.
- **A jump up onto a narrow ledge is taken standing.** The jump helper
  ran at a jump up onto the dining room's balcony rail, a metre wide with
  a 12 metre drop behind it, and flew over it. A jump up whose landing
  has a drop just beyond it now counts as small, and is taken standing
  against the side.
- **A drop step.** A new kind of plan step, drop: walk to it, down off an
  edge, a fall that hurts. The way-finder will not take a fall of more
  than about 6 metres on its own; with a drop step next it takes one of
  up to 11, so the way down through the library's skylight is found.

## 0486 - menu-read-key-choices

- **F7 in a menu says what is on it.** In the pause menu F7 read only
  "Version:", the label in the menu's corner without its value: one
  stray word, heard by the tester in the Super Soldier fight. F7 in a
  menu now says its name, what can be chosen on it, then its own words:
  "Game paused. In-game menu. Choices: Save, Load, Controls, Options,
  System, Exit." The version corner is left out.
- **The Load and Save menus' save details.** They were read as stray
  letters: the screen points them at a buffer gone once drawn. They are
  read from where the game keeps them.
- Words that only repeat a choice are not said twice. A book's or the
  notebook's page is read as before.

## 0487 - test-kills-wear-down-first

- **Unhallowed Ground can be left in a test run.** The test command that
  fells enemies near the player killed in one blow, so a level's script
  waiting on an enemy's pain never ran. In Unhallowed Ground the first
  super soldier's pain calls the second, and the way out opens only once
  both are dead: the second never came. He is now worn to one health
  first, then felled. Only the test command changes; play is as before.
- Unhallowed Ground needs no plan: O's own way-finding and the level's
  objectives took the test run through the whole level, both super
  soldiers and the way out to the next level in 6 minutes 41 seconds.

## 0488 - castle-ladder-face-press-catch-up-lifts

- **A ladder is climbed from the side the body fits.** The ladder in
  Castle Wolfenstein's switch room has wooden rungs on its east side in
  front of the part of the wall the game climbs. Both sides passed O's
  test, O chose the east one, and the climb never started. When the two
  sides differ, a test with the player's own size, as the game's ladder
  check uses, now decides: the ladder is climbed from the west.
- **A switch step is not skipped on the way back.** Going back past the
  switch room, the plan counted the switch as done without it being
  pressed, and the great doors stayed shut. The plan no longer jumps
  past a press or break step that is not done.
- **A lift does not pull O off the plan.** When a lift came down, O
  offered to lead to it; past the ladder it led round the castle to a
  lift away from the plan's way. Now O leads to a lift only when there is
  no plan, or the plan's next step is near the lift; otherwise the lift is
  only announced.

## 0489 - heinrich-range-boss-health-loaded-weapons

- **O keeps you at range from Heinrich.** O used to lead straight to
  him, and the test player was stamped down three times running. Now,
  closer than 13 metres (his stomp reaches 12), O turns you to open
  ground away from him. At 13 to 30 metres, in sight, O locks you on to
  him to fire from where you stand. A zombie knight nearer than he is
  comes first: O locks on to it. If you hold a Panzerfaust or grenade
  launcher with the knight within 6 metres, O says the blast hurts you
  too and names the Venom.
- **A boss's health is told as you hurt him.** "Hit Heinrich" first,
  then each tenth gone: "Heinrich, 70 percent left". Also for Helga,
  the Super Soldier and the proto soldier.
- **Out of ammo names the weapons still loaded.** "Out of ammo. Loaded
  still: 0 Tesla Gun, 9 Flamethrower, 8 Venom". The test player's Venom
  ran dry and the game put the knife in hand.
- **The way back to a boss after a reload.** Reloaded at the end
  level's start, O said "No way to Heinrich: a locked door" and went
  back and forth from the barn. A boss now gets the objective's way
  finding, on through the openings toward him.

## 0490 - cutscene-voice-ducking

In the Super Soldier's cutscene, Deathshead's words were covered by the
lab's alarms, the doors, the Super Soldier's breathing and the music.
Recorded from the game, his first line was 7 dB quieter than the rest.

- **Other sounds turn down while a cutscene voice speaks.** During a
  cutscene, while a scripted line plays, every sound from a place in the
  world, and the music, drops to about a third (`s_etaDuck` 0.3). The
  drop takes a fifth of a second, and everything comes back up over
  eight tenths of a second after the line.
- **Only in cutscenes.** Outside them nothing changes, so Deathshead's
  taunts during the fight don't hide the fight.
- Recorded again, the other sounds under his first line are 7.6 dB
  quieter than just before it, and the line is now as loud as the rest
  instead of 7 dB under it.

## 0491 - super-soldier-tesla-panzerfaust

- **The Super Soldier's weapons, told right.** The description after his
  cutscene said he had a Venom gun and a rocket launcher. The level's
  script gives him the Tesla gun and the Panzerfaust (three rockets).
  It now says: "a Tesla gun that throws lightning at you close up, and a
  Panzerfaust". The tester, who fought him sighted, corrected it.

## 0492 - heinrich-stomp-warning-dead-first-stop-in-range

- **Stomp warning.** When Heinrich starts a stomp, within 26 metres, the
  game says "Stomp, jump!" and where he is. A jump as he lands clears it.
- **His dead first.** O locks on the zombie woman first, wherever she is
  in sight within 25 metres: she throws ghosts from afar. Then a knight
  within 6 metres, and says how many knights are up. Knights further off
  are left: each three killed, he raises three more.
- **O stops you in range.** O leads toward Heinrich and stops you 20
  metres short, in sight of him, aimed at him: "Stand still: aimed at
  him, fire. Keep over 12 meters". Led on to him, the test player walked
  from 40 metres to 1, into his stomp and his blade, and died six times.
  A spot set 20 metres short of him lay in the walls, so arriving is
  counted by distance and sight instead.
- **A knight on you takes the lock.** Locked on Heinrich, a knight or
  zombie that hits you within 4 metres takes the lock: "Zombie warrior on
  you: locked on to it, fire. O turns you back to Heinrich".
- **Health further off.** In his fight O looks for health within 80
  metres, not 40: the west health is past that.

The test player still loses this fight: it never brought Heinrich below
full health. It holds fire in short bursts and walks again every few
seconds, so the run tests the help, not a win.

## Paderborn village's plan

Paderborn village, the level after the Bramburg Dam, has a plan
(`release/rtcw/eta_plans/village2.plan`). Every alarm in the village
ends the same way: one guard runs to one alarm box. Anyone who sees the
player, hears a shot or finds a body sets him off. So the plan keeps the
player out of sight first and makes the alarm safe before any officer
falls:

- **The underground first**, past the officers: south-west along its
  long passage, north up a side passage to a small button low on the
  north wall, which slides open a hidden wall in the wine cellar, then
  between the wine racks to the ladder up and out into a house on the
  square.
- **The first alarm box**, on the house at the north of the square: shot
  from in front of it, at head height. Its guard comes out of the
  underground's house with the player, so it is shot at once; once it is
  dead, no alarm can ring.
- **The five officers**, one by one: Hochstedder by the inn, von Stauff
  by the river, Strache in the south-east corner (into his house by the
  steps from the street, then west through a door and round into his
  room), Burkhalter in his library (into his house by its lane door, the
  way his own guards run out of it), and Haupman in the west, reached
  out of the north side of Burkhalter's house, across the open ground and
  down the steps to the street. The lane by the library has a ladder,
  but it is climbed from the street, not from the lane.
- **The second alarm box**, on the wall by the road to the chateau, shot
  before its guard gets to it, and then north-west along the road to the
  chateau.

Played through in one run from the level's start, about ten minutes: all
five officers, both alarm boxes, no alarm, all seven objectives, and the
chateau loads.

## Chateau Schufstaffel's plan

Chateau Schufstaffel, after Paderborn village, has a plan
(`release/rtcw/eta_plans/chateau.plan`):

- **Up from the wine cellar** through the cellars and their passages to
  the long stairs up to the floor above.
- **The east wing's double doors** are unlocked by the first guard who
  comes down its corridor (nazi11). He comes once the ballroom is
  alerted; a player who slipped by it wakes him at the top of the stairs,
  and the plan's fight step waits for him there.
- **Over the balcony.** The library's own doors open only from inside,
  so the way in is from the roof: out of the dining room's north-west
  corner, a standing jump up onto its balcony's rail, along the rail and
  the narrow ledge over the hall 12 metres below, up the ladder at the
  ledge's west end, across the roof, a pane of the library's skylight
  shot out, and down through it (the fall hurts).
- **General von Shurber**, the first objective, is the officer the level
  calls nazi18. He comes in when the player climbs that ladder and walks
  up and down a room at the far end of the hallway west of the library,
  through two pairs of double doors that unlock as the player comes. The
  plan goes to him and back; the way out stays shut until he is dead.
- **Out**: down the library's stairs to the hall at the chateau's back,
  where a rocket blows open its wooden wall, east to the last hallway,
  whose guards unlock the door north, and out at the chateau's back.

Played through in one run from the level's start, about five minutes:
the general, both objectives, and the next level, Unhallowed Ground,
loads.

## The Dig's plan

The Dig, after Unhallowed Ground, has a plan
(`release/rtcw/eta_plans/dig.plan`):

- **Not the locked door.** The short way east goes through a wooden
  door that is locked from the west. It is unlocked only from its far
  side, as a shortcut back, so it is no way on.
- **Down the hole** past the wooden door at the start, into the deep
  lake below. The water is deep enough that the fall does not hurt.
- **Across the lake** along its bottom and shore, east and north, to
  the foot of the first ladder.
- **Up three ladders** to the top of the dig site.
- **Through the boards.** The opening east to the castle is nailed shut
  with wooden boards. The plan's break step stands the player just
  south-west of them, where the way up leads, and aims at the nearest
  board; once it breaks, the way on is open.

Played through in one run from the level's start, about nine minutes:
both objectives, and the next level, Castle Wolfenstein, loads.

## Castle Wolfenstein's plan

Castle Wolfenstein, after The Dig, has a plan
(`release/rtcw/eta_plans/castle.plan`):

- **Out of the cellar** by shooting down the loose rubble in the
  opening in its west wall, square on, into the crypt.
- **The crypt's dead**: four must fall, then the level breaks the
  crypt's south wall itself. Through it, the switch at the end of the
  passage opens a door at the crypt's north end.
- **North and up** through the passages and stairs to the gallery over
  the great hall, then off its broken edge, a drop into the hall that
  hurts, and east into the chapel, whose doors shut behind.
- **Through the hole in the balcony floor**: up from the chapel, round
  the upper corridors to the balcony over the hall, and down through the
  hole in its floor, a drop that does not hurt.
- **The switch room**: down the ladder shaft, north to the switch on
  the west wall, which opens the great double doors in the hall, then
  back up the ladder from its west side.
- **Out to the dig**: back down the stairs into the hall, north through
  the great double doors, and out to the dig site.

Played through in one run from the level's start, about 31 minutes:
the objective, and the next level loads.

## 0493 - super-soldier-fire-warnings-button-after-death

- **Rocket and lightning warnings.** When the Super Soldier or a proto
  soldier fires his Panzerfaust within 50 metres, the game says at once
  "Rocket!", who, where and how far, then "aside, A or D": the rocket is
  slow enough to step out of its way. When one starts a burst of his
  Tesla gun within its reach, about 50 metres, it says "Lightning!" and
  "behind cover", at most once every two and a half seconds. The test
  player had lost all its health to him in twelve seconds, never knowing
  what came.
- **The start button again after a death.** In the Super Soldier's level,
  after a death the game goes back to the start with the great door down
  again. The plan had the button by it still pressed, and O said for
  seven minutes there was no way on. Now a button whose door is back
  down counts as not pressed, and O leads to it again.
- **No health pack past the boss.** In the boss fight, O no longer leads
  to a health pack with the boss on the way to it, within 6 metres of
  the line there. At 37 health the test player was led toward a pack 25
  metres on, with the Super Soldier in between, and died on the way.

With these, the test player (blind, by the speech alone) killed both
proto soldiers and the Super Soldier without dying in those fights.

## 0494 - gas-tank-warning-boss-fight

- **Gas tank warning.** In a boss fight, within 7 metres of a gas tank
  still standing, on the same floor, the game says "Gas tank, 4 meters,
  behind left: he shoots it, its blast kills. Get away from it", and
  again every 6 seconds while there. The Super Soldier's lab has five;
  with the player by one he fires a rocket into it, and its blast does
  1000, whatever the health. A tank already blown is not said. The
  tanks are found from the level's own data: any breakable whose blast
  does 500 or more.
- **O keeps away from them.** O leads to no health pack within 5 metres
  of a live tank, and backs you off onto no spot near one.

## 0495 - glass-cover-boss-fight

- **Behind the glass.** In a boss fight, stepping where the level's own
  glass (and the wall under it) stands between the boss and you, the
  game says "Behind the glass: he can't hit you through it. Super
  soldier, 17 meters, ahead right. He comes round by its open ends".
  Said once on coming in, not again for ten seconds. The Super
  Soldier's hall has such a room along its east wall, open at both
  ends; his lightning and rockets stop on the glass. Found from the
  level's data: unbreakable world glass between his eyes and your legs,
  middle and eyes, within 30 metres.
- **O leads there when hurt.** Hurt in a boss fight, O leads behind the
  glass first when it is on the way to the health (no more than 8
  metres round, and nearer the health than where you are): "Hurt, 70
  health: behind the glass first, 9 meters, ahead: he can't hit you
  through it. Then the health, 12 meters on". With no health clear of
  him, O leads there to wait, and to fire as he comes round its ends.
  Only ground a body's width in from the glass's ends, on your floor,
  within 20 metres, and not by a live gas tank. Behind the glass
  already, O leads on to the health. If the boss falls on the way, the
  lead drops: "No need for the glass now".
- **The fight goes on while a boss lives.** "Fight over" is not said
  while a boss is alive: behind the glass he is out of sight, and the
  test player heard "Fight over" with him 13 metres off. U, with no
  enemy in sight, names the Super Soldier still alive, as it did
  Heinrich and Helga.

## 0496 - mp-route-boss-stubs

- **The Mac build builds again.** Multiplayer compiles the same route
  file as the campaign, without the campaign's bosses. Heinrich's
  marker (0492) called three campaign functions there, never declared
  in multiplayer, and the Mac's compiler refuses that: test build 306
  stopped on it. Multiplayer now has stand-ins that say no boss is
  alive, so nothing changes there.

## 0497 - glass-way-past-boss-health-same-floor

Tested by placing a hurt test player on the Super Soldier's hall floor
during the fight.

- **The glass as the way past him.** With the Super Soldier standing
  between you and the health, O ruled the packs out and said "No health
  clear of him now". The glass is the covered way past him, so O now
  also looks for health from behind it. Hurt west of the glass with him
  8 metres off, the test player heard "Hurt, 57 health: behind the
  glass first, 10 meters, right: he can't hit you through it. Then the
  health, 14 meters on: O again leads there". Behind the glass, O led
  on to the five packs on the hall's floor.
- **Health on your floor first.** A room above the glass holds two
  packs, nearer than the five on the hall's floor, but reached only by a
  locked door far round, and O led the test player up toward it. O now
  picks a pack within 3 metres of your height when there is one.
- **Behind the glass with no health clear: stay.** "Hurt, 40 health:
  behind the glass, stay. No health clear of him now", where he is, and
  "fire as he comes round its ends", not led out to him.
- **U while he is out of sight.** "No enemy in sight. Super soldier
  still alive, out of sight, 10 meters, behind left". 0495 had U lead
  to him then, and the test player was walked out from behind the
  glass to him; U now only says where he is.
- **When he falls**, a lead to the glass drops with "He is down: no
  need for the glass now. O leads on".
- **A test command,** `eta_sethealth N`, with cheats on only, sets the
  player's health: a test player in the hall went from full health to
  dead in four seconds, too fast to see where O leads the hurt.

## 0498 - heinrich-round-him-to-the-health

Tested by putting a hurt test player beside Heinrich, with the health
on the far side of him.

- **Round him, then the health.** When the way to the health passed
  Heinrich, O led straight through his stomp. O now finds a spot 16 to
  24 metres to one side of him, clear of the stomp, and leads there
  first. The test player heard "Hurt, 60 health: the health is past
  Heinrich. Round him first, 29 meters, ahead left, wide of his stomp.
  Then the health, 64 meters on: O again leads there. Heinrich, 16
  meters", and the marker said "Round Heinrich, then O for the health".
- **Wider clearance for him.** Health counts as in his way within 13
  metres of Heinrich (his stomp reaches 12); the other bosses keep 6.
- **When the way does not pass him,** O leads to the health as before,
  and names where he is.
- **A test command,** `eta_besideboss METERS`, with cheats on only, puts
  the player that many metres east of a living Heinrich, facing him.
- **In an ordinary run,** hurt to 60 by the fight's own blows, the
  test player heard the same round-him lead, followed the marker round
  him, took the health and beat Heinrich: "Mission complete".
- The old boss tests still pass: the Super Soldier is beaten, the glass
  lead still says "Behind the glass first", and Heinrich is beaten from
  the level's start with the mission complete.

## 0499 - rocket-dodge-hurt-near-proto

Asked for after the Super Soldier's level: his rockets, and the proto
soldiers', come too fast to dodge by ear.

- **Rockets dodged for you.** When the Super Soldier or a proto soldier
  fires a rocket at you, you step aside at once, to the side with open
  floor (no wall, no drop), far enough to clear the blast. Then you hear
  "Rocket, dodged left" or "right", and where he is. In the air, or with
  no room either side, there is no step and the old warning is said.
- **A setting:** "Stepped aside from rockets by itself", on the Moving
  page (`eta_rocketDodge`, on by default). Off leaves dodging to you.
- **Hurt near a proto soldier,** O now leads to the health the way it
  does near a boss: round him, not past him, and it names where he is.
  It does not lead you to a proto soldier for this.
- The old boss tests were rerun: the Super Soldier is beaten, the glass
  lead still says "Behind the glass first", Heinrich is beaten from the
  level's start with the objective done, and the hurt-beside-Heinrich
  test still leads round him to the health with no deaths.

## 0500 - rocket-dodge-any-way-hurt-lead-first

The tester, build rtcw-test-410: "I almost reached the health packs,
but even though I was dodging the rockets from the Super Soldier, he
blew them up with me altogether." In tests the step failed at the
packs: at the bench's two end packs there was no room either side, he
walked up to three metres and his rockets landed before the step moved
you, and a rocket by a gas tank killed at any health.

- **The step goes any of seven ways:** the two sides, back, the back and
  front diagonals; never straight at him. The way that ends furthest
  from the rocket's line wins, clear of its 3-metre blast if there is
  room, never toward a gas tank within 4 metres. You hear the way from
  where you face: "Rocket, dodged back left. Super soldier behind, 4".
- **The step is not undone.** Its speed is set and held till it is done,
  so walking cannot cancel it, then it slows to a walk. It works on
  stairs and in the air too.
- **From under five metres** the rocket lands in a twentieth of a
  second, so the first part of the step is made at once.
- **Fired wide of you, no step:** "Rocket, wide of you. Super soldier
  ahead, 12". The step follows the rocket's own path, known as he fires,
  not a guess at his aim. A rocket wide of you that lands by a gas tank
  whose blast reaches you still makes you step.
- **In cover, no step:** with the glass or a wall between you and him,
  now and where your walking takes you, "Rocket, you are in cover:
  stay". With no room any way: "Rocket! No room to step".
- **"Rockets next: Super soldier ahead, 9 meters"** when he takes out
  his rocket launcher within 15 metres, in sight. The first rocket
  comes about half a second later.
- **Hurt, the health comes first.** In a fight with the Super Soldier
  or near a proto soldier, from 75 health down, O leads to the health and cover
  before the level's next step and before a lead O set earlier. O named
  "the switch that opens the door" 325 times in the tests before, 65
  after.
- **Kept off him.** Led to the health or cover with him within 6 metres,
  you are turned away at once, not only on O: "Too close: Super
  soldier, 4 meters, ahead. Back, W: turned away from him. The health
  after". At 8 metres, or at the spot, O leads on to the health. Not
  with the health in reach (one F takes it), nor with the glass within
  6 metres, and no more than twice in 30 seconds: then "Proto soldier
  keeps by the way to the health: straight on to it, W".
- **Out from the glass between his volleys.** Behind the glass, with
  health to go to, O waits while he holds the rocket launcher, a rocket
  came in the last 2.5 seconds, or he is within 8 metres: "Hurt, 50
  health: behind the glass, wait". When it is safe: "Now, go. Hurt, 50
  health: to the health, 6 meters, left".
- **Middle packs first.** A pack taken standing in a corner, as at the
  bench's two ends, counts as further off. A pack on another floor is
  chosen only if O's way reaches it: O led under the two packs above
  the glass, behind a locked door.
- **Gas tanks.** Waiting behind the glass by a tank, O leads along the
  glass away from it, then "stay". Within 4 metres of one: "Gas tank,
  2 meters, ahead: its blast kills. Move on, W".
- **"In his sight now"** and "Out of his sight" while O leads you to the
  health.
- **The setting** (`eta_rocketDodge`) still works: off, no step is made
  and the old "Rocket! aside, A or D" is said.

Tested with the boss test from the diagnosis: 30 fights from 9 starting
spots, hurt and led to the health by O, W held with auto steer, with
logging added to a test copy only. Before (0499) and after:

| Rockets | Before: fired, would hurt, would kill at 50 | After |
|---|---|---|
| All | 427, 140, 101 | 582, 23, 14 |
| At a floor pack (within 3.75 m) | 74, 38, 32 | 120, 2, 0 |
| Fired from under 4 m | 190, 80, 61 | 86, 6, 2 |
| Gas tank blast on you | 8 | 3 |

- You reach the packs more: at one in 23 of the 24 test fights (before
  18), 113 times (before 74).
- The six real fights at 60 health: before, all six died to his
  lightning gun; after, five did, and one lived the whole 150 seconds.
  No rocket killed in them either way. The lightning is for later.
- What still kills, 14 rockets: 6 with no room any way, 4 of them with
  the test player standing in the hall's south-west corner; 5 that hit
  after a step, aimed ahead of a walking player; 3 by a gas tank.
- With `eta_rocketDodge 0`, 2 fights, 33 rockets: no step, the old
  warning each time.

### Checked again before release

Found and fixed:

- **Heinrich:** the hurt lead first counted Heinrich and Olaric, who
  count as alive anywhere in their level. Hurt beside Heinrich, O led
  straight at him ("The nearest Heinrich still alive") 39 times and the
  test player died. Now only the Super Soldier and proto soldiers: the
  same test said "Round Heinrich" 8 times, no deaths, Heinrich beaten.
- **The step went by a guess at his aim**, so a rocket led ahead of a
  walking player hit after the step. Now by the rocket's real path.
- **Rockets not at you** (a door blast) still stepped you off a pack or
  out of cover. Now "wide of you", no step: 18 such rockets, none hurt.
- **Backed off from the pack in reach**, and out from behind the glass.
- **Back and forth:** a proto soldier standing by the way to the health
  sent the test player back and forth 8 times, the health never
  reached.
- **"He is down: no need for the glass now"** was said beside a living
  proto soldier.

Tests, with the same logging and starting spots: 36 fights, 509
rockets. All: 20 would hurt, 15 kill at 50 health. At a floor pack:
113, none hurt. Fired from under 4 m: 127, 6 hurt, 3 kill. Wide of you:
18, none hurt. In cover: 39, none hurt. What still kills: 9 with no
room to step (6 at one corner spot), 5 gas tank blasts after a step (a
tank's blast reaches some 13 metres, past any step), 1 hit after a
step. Six real fights at 60 health: five died, four to the lightning
gun, one to a gas tank. With `eta_rocketDodge 0`: 36 rockets, no step,
the old warning each time.

The old boss tests: the Super Soldier beaten in three runs, Heinrich
beaten from the level's start ("Mission complete"), and the
hurt-beside-Heinrich test as above. The whole-level run died once
early, before and after these fixes alike, and ran out of time before
the boss. "Behind the glass first" was not said in these runs:
the Super Soldier was beaten before the test hurt the player; the
glass lead itself is unchanged, and was said 3 times in the run before
these fixes.

Still open: after "Marker reached, the health: in reach. F uses it",
O's next press can name "the switch that opens the door"; packs were
taken in 3 of 36 fights. And the gas tanks.


## 0501 - boss-packs-taken-gas-tanks-kept-off

After 0500, two things still went wrong on the Super Soldier level. The
health packs were reached but not taken: after "Marker reached, the
health: in reach. F uses it", the next press could name "the switch
that opens the door", and packs were taken in 3 of 36 test fights. And
a rocket by a gas tank blew it up with the player in its blast.

What was measured:

- **The tanks.** Five stand on the fight's floor: one at each open end
  of the glass room - south, where O had you wait, and north, on the
  way to the bench - and three in the hall's west part. A tank's blast
  does 1000 at the tank, falling off evenly to nothing at 26 metres,
  with nothing of the level between: half at 13 metres, and enough to
  kill at full health out to some 23 metres. No step gets out of that.
  His rocket blows a tank up when it lands on it or close by. Every
  tank blast in the tests came with the player one to five metres from
  a tank when he fired, mostly the glass room's south one, on the way
  to or from the glass or waiting there: a rocket fired at them landed
  by it, or flew on past them into it.
- **The packs.** His five packs lie on a bench, one step high. The
  bench stops you about a metre short, so touch never takes them; F
  must. "Marker reached, the health" was said 257 times three metres
  off, out of F's reach. When it was in reach, F went to the thing O
  had led to before, the level plan's switch: a pack was taken after 11
  of 351 arrivals. And one pack gives 25: from 50 health O went back to
  the level's next step with four packs still beside you.

What changed:

- **The pack is taken for you.** O's lead to the health ends with the
  pack within reach, a step from the bench. There you hear "Marker
  reached, the health: taking it", and you are turned to it and it is
  used, as F would. F now goes to the pack, not the switch, and lets
  go of it once it is taken.
- **On to the next pack until healed.** Taken under 100 with another
  pack within 4 metres: "Health 75. Next pack, 1 meter, ahead right",
  and it is taken the same way. O stays on the health below 100 while a
  pack is beside you, not only at 75 and below.
- **No switch over the health.** Saying the objective also picks the
  level's next step, the switch, for O's next press, and that pick won
  over the health: hurt, the first press of the fight named "the
  switch that opens the door" in 23 of 30 test fights. Hurt in his
  fight, that pick is now dropped and O leads to the health. A place
  you pick yourself still comes first.
- **Kept out of a tank's blast.** O no longer leads to, or has you wait
  at, a spot within 6 metres of a tank, whether he sees it from where
  he is now or not, or with a tank in his sight up to 12 metres behind
  you on his line of fire. This covers the health, the glass, the wait
  behind the glass, the place to back off to and the way round him.
- **Waiting short of a tank.** Led past a tank within 7 metres while
  his rockets are out and he is 8 metres off or more: "Gas tank ahead,
  6 meters, ahead left. Wait: his rockets are out. Now is said when to
  pass it". At most 10 seconds later, once the volley is over: "Now,
  past the tank. Hurt, 50 health: to the health, ...". Then no new
  wait for 8 seconds, the time to pass it.
- **The step weighs the tank's blast.** A rocket you step away from
  flies on and can land by a tank. Each of the seven ways is now judged
  by how much of that blast would reach where the step ends; a way with
  a wall between you and the tank wins. In cover from him you still
  step if the rocket lands by a tank whose blast reaches you there: a
  wall between you and him is not one between you and the tank. If
  the way the tank's blast reaches least does not clear his own blast,
  it is taken only when it gets you out of more of the tank's blast
  than standing still; if not, the best way that clears his blast.
  "In cover: stay" now also needs his rocket's own path, from his
  muzzle to where it meets the level, to miss you: hidden from his eyes
  by a door's edge, but not from his muzzle, a test player was told to
  stay and was hit. With `eta_rocketDodge 0` there is still no step.
- **Shorter warnings.** "Gas tank, 6 meters, left: keep away". Within 4
  metres, as before: "its blast kills. Move on, W". With his rocket
  launcher out and a tank past you on his line: "Gas tank past you in
  his line, 9 meters, behind left: step aside".

Not done: telling you to shoot a tank first. Its blast kills out to
some 23 metres in sight, further than the fight's rooms are long, so
there is no safe distance to shoot it from. The game's own damage is
not changed.

Tests, with the same logging and the same 30 starting spots as 0500,
god mode at 50 health, before (0500) and after (0501):

| | 0500 | 0501 |
|---|---|---|
| Packs taken | 8, in 3 of 30 fights | 111, in 26 of 30 fights |
| Health gained from packs | 200 | 2775 |
| O named the switch | 119 times | 17 times |
| Gas tank blasts on you | 6 | 1 |
| Tank blast damage, summed | 5439 | 846 |
| Rockets | 496 | 562 |
| All rockets: would hurt, kill at 50 | 20, 15 | 33, 21 |
| Stepped from: hurt, kill at 50 | 11 of 431, 6 | 13 of 507, 2 |
| No room to step: kill at 50 | 9 of 9 | 19 of 20 |
| Fired from under 4 m: hurt, kill at 50 | 6 of 125, 3 | 17 of 184, 12 |
| In cover, no step: hurt | 0 of 39 | 0 of 22 |

The one tank blast left came at the test's start: the test player was
walking toward the switch the moment the fight began, by the glass
room's south tank, before any press of O.

What got worse is rockets fired from close up. Now that the packs are
taken, you stand at the bench for several seconds, and he walks up to
it. The bench's ends are tight: at three metres no step clears his
blast there, so 6 of the 20 rockets with no room to step were at the
bench. 9 more were at one corner of the hall, where the test player
holds W into the wall; that happened before too. All rocket damage
summed, his own and the tanks': 6225 before, 2560 after, against 2775
health taken from packs instead of 200.

Twelve real fights at 60 health, no god mode: 11 died before and 11
after. Before: 10 to the lightning gun, 1 to a gas tank. After: 10 to
the lightning gun, 1 to a proto soldier's Venom gun, none to a tank.
Packs taken: 0 before, 5 in 2 fights after. The lightning gun close up
is still what kills in a real fight; this patch does not change that.

With `eta_rocketDodge 0` (two fights): 37 rockets, no step, no tank
blast, the old "Rocket!" warning each time.

The old boss tests: the Super Soldier beaten, Heinrich beaten with the
player hurt ("Mission complete", no deaths), and hurt near a proto
soldier with no deaths, as before.

A second check of this patch, with its own runs, found six faults,
fixed here:

- "Marker reached, wait, gas tank ahead" was said in the same instant
  as the warning and cut it off, on a Mac where each line cuts off the
  one before. The wait's marker is now reached without a word.
- At the 10-second cap, with his rockets still out, the lead said
  "Now, past the tank" and then "Wait" again a fifth of a second
  later. No new wait now for 8 seconds after "Now, past".
- "Gas tank behind you, in his line" ignored which way you face. It
  is now "Gas tank past you in his line, 10 meters, behind right:
  step aside", the direction from where you look.
- With a tank near, the step could be dropped altogether: the way the
  tank's blast reached least did not clear his, and no other was
  tried. The best way that clears his blast is taken then.
- "In cover: stay" was judged from his eyes alone. Twice in 11 test
  fights a door's edge hid the player from his eyes but not from his
  muzzle, and the rocket hurt them, once straight on. His rocket's own path is
  now checked as well. In the 10 fights after, the 8 rockets met in
  cover hurt no one.
- F kept the health as the thing it led to for 15 minutes after the
  pack was taken, so F with nothing in reach could lead back to the
  empty bench. It lets go once the pack is taken and none is beside
  you.

After these fixes, 10 god-mode fights at 50 health: 212 rockets, 197
stepped from; packs taken 27 times in 8 fights; O named the switch 0
times; one tank blast, where the test player held W past the glass
wait spot it had just been told to stay at. Speech per fight was about
the same as before. The Super Soldier beaten, the glass corridor
lead ("behind the glass first" 3 times), hurt beside Heinrich
("Round Heinrich" 7 times, "Mission complete"), Heinrich beaten from
the level's start, and the proto soldier test: as before. Two real
fights at 60 health died to the lightning gun within 15 seconds, as
before.

Still open: the lightning gun close up, which kills in real fights;
the bench's tight ends, where no step clears his blast when he walks
up close; and the whole-level run, which still dies to the first
proto soldier's lightning gun and does not reach the Super Soldier;
an 0500 run beside it did the same, 4 deaths each.

## 0503 - boss-health-only-where-the-way-goes

The tester, hurt in the Super Soldier's fight, said O still led the
wrong way. The fight starts in the room above his hall, and there O
went round in circles: "Hurt, 50 health: to the health, 20 meters",
then "The way to the health is through a locked door. A switch opens
it", then "No way to the switch from here yet", then the health again,
over the fences and back, and never down to the hall.

What was measured: the health O chose was the two packs in the room
above his glass. They stand level with the room the fight starts in,
and packs on your own floor were chosen first without asking whether
the way reaches them; 0500 asked that only of packs on another floor.
The way to them goes through a locked door, and from where the fight
starts the way to its switch is not found either. The route search to
them answered "no way" from there.

What changed: hurt in a boss fight, a pack on your own floor is now
chosen only if the way reaches it from where you stand, as for one on
another floor. A pack ruled out takes the one beside it with it - the
second pack above the glass lies a metre from the first. Then O leads
to the next pack, here the five on the bench in his hall.

The test, from the start of his fight at 50 health, holding W, O every
two seconds and F pressed as a player would: before, O went round the
upper rooms for the whole 90 seconds. After, O led down the west stairs,
behind the glass, and to the bench, and the packs were taken, up to 98
health.

Still open: as before, the lightning gun close up, and the bench's
tight ends. At the very start O can still name the Super Soldier
before the health, when every pack is past him.
