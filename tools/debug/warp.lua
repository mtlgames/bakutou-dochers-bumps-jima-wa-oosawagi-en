-- Debug warp: from a cold boot, wait for the title menu, then go to one scene by name (list and proof: scenes.tsv).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='clear_yatta'" --frames 1240
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL (the main state byte). SCENE_OK also needs the scene's own page
--   variable (page) or code address (mark) to be reached, so a loader that ignored a poke can't pass.
-- Options: WIN=1 lets player 1 win every battle after 3 seconds (with --mash 30 from prologue_1 it plays the story to
-- the credits); WIN=2 player 2, and so on. EXPLORE=1 logs every main-state change. FLOW=1 shoots each screen the game
-- goes through as s<nth>_<state>_<frames on it>.png (tools/tour.py). SPACE=1 opens the space stage once the title is up,
-- as its button sequence does (R L Up Down X Y B A, at most 5 frames apart from the end of the fade: too fast to script).
-- How it works (docs/re/engine.md): $7E0001 is the main state, so writing a loader's number there loads its scene.
-- RAM the scene reads is written just before; a page index that the init code zeroes is written from an exec hook
-- placed right after the zeroing.

local mem = emu.memType.snesMemory
local STATE = 0x7E0001
local function peek16(a) return emu.read(a, mem) | emu.read(a + 1, mem) << 8 end
local function poke16(a, v) emu.write(a, v & 0xFF, mem); emu.write(a + 1, v >> 8, mem) end

-- Variables (all 16-bit)
local FLAGS = 0x7E0014                       -- 1: space stage open, 4: hard mode (L+R at power-on), 8: 2nd secret boot
local MODE_BITS = 0x7E000E                   -- 0x40: password is typed in, 0x80: characters can be chosen
local MENU = 0x7EA004                        -- title choice: 0 story, 1 password, 2 battle
local PLAYERS, WINS_NEEDED = 0x7EA002, 0x7EA012
local STAGE = 0x7E3800                       -- 0-5
local CHAR, WINNER = 0x7E3802, 0x7E3852      -- CHAR + 2n: player n's character 0-7; WINNER: player 0-3
local STARS = 0x7EA016                       -- + 2n: player n's stars
local CREDITS_LEFT = 0x7EA014                -- continues, BCD
local RANDOM = 0x7E01D8                      -- the stage-clear line drawn, until a rule accepts it
local SCROLL_Y = 0x7E286E
local BATTLE, BATTLE_END = 0x0E, 0x0F        -- main states

-- state: loader number. ram: {addr, value}... written with it. hook: {code address, {task offset, value}...,
-- ram = {...}} run each time the code gets there. keys: route after the warp.
-- page: {task offset, value}, needs a hook. mark: code address that only runs once the wanted text is up.
local SCENES = {
  title       = { state = 0x01 },
  title_red   = { state = 0x01, ram = { { FLAGS, 4 } } },
  title_pink  = { state = 0x01, ram = { { FLAGS, 8 } } },
  -- The pad code finds a multitap in port 1 (bit 7 of $60) or a mouse/Super Scope (bits of $6F).
  title_tap   = { state = 0x01, hook = { 0x82C33B, ram = { { 0x7E0060, 0x80 } } }, mark = 0x82C378 },
  title_mouse = { state = 0x01, hook = { 0x82C34B, ram = { { 0x7E006F, 0x02 } } }, mark = 0x82C396 },
  island      = { state = 0x0B },
  draw        = { state = 0x23 },
  gameover    = { state = 0x33 },
  podium      = { state = 0x35, ram = { { CHAR, 0 }, { CHAR + 2, 1 }, { CHAR + 4, 2 } } },
  password    = { state = 0x1F },                                   -- story: "write this down"
  pass_entry  = { state = 0x1F, ram = { { MODE_BITS, 0x40 } } },
  pass_wrong  = { state = 0x1F, ram = { { MODE_BITS, 0x40 } }, keys = { "- 200", "start 6" }, mark = 0x82C01B },
  continue_y  = { state = 0x11, ram = { { CREDITS_LEFT, 5 } } },
  continue_n  = { state = 0x11, ram = { { CREDITS_LEFT, 5 } }, keys = { "- 200", "down 6" }, mark = 0x82CE16 },
  chars_story = { state = 0x17, ram = { { MODE_BITS, 0x80 }, { PLAYERS, 1 } } },
  chars_vs    = { state = 0x17, ram = { { MENU, 2 }, { MODE_BITS, 0x80 }, { PLAYERS, 4 } } },
  chars_pass  = { state = 0x17, ram = { { MENU, 1 }, { PLAYERS, 1 } } },  -- after a password: nothing to choose
  setup       = { state = 0x1D, ram = { { MENU, 2 }, { PLAYERS, 2 } } },
  setup_tap   = { state = 0x1D, ram = { { MENU, 2 }, { PLAYERS, 4 } }, keys = { "- 200", "start 6" }, mark = 0x82B86A },
  -- 4 players with a multitap (bits 6-7 of $60) but a pad missing
  setup_pad   = { state = 0x1D, ram = { { MENU, 2 }, { PLAYERS, 4 } }, keys = { "- 200", "start 6" },
                  hook = { 0x82B7F3, ram = { { 0x7E0060, 0x40 } } }, mark = 0x82B87E },
  map_vs      = { state = 0x19, ram = { { MENU, 2 }, { FLAGS, 1 } } },
  arena_pick  = { state = 0x0D, ram = { { MENU, 2 }, { PLAYERS, 2 } } },
}

for n = 0, 7 do
  SCENES["rules_" .. n + 1] = { state = 0x0B, hook = { 0x82AE31, { 0x16, n } }, page = { 0x16, n } }
  SCENES["profile_" .. n + 1] = { state = 0x1B, hook = { 0x82B019, { 0x10, n } }, page = { 0x10, n } }
end
for n = 0, 3 do
  SCENES["won_" .. n + 1] = { state = 0x2C, ram = { { WINNER, n }, { CHAR + 2 * n, n } } }
end
-- Scrolling text: $12 = the next page to load. Even and odd pages go to two halves of the tilemap, so a run can only
-- start at page 1 or 3; the others are the same runs, later. $10 = the credits' character, which ends them at 8.
for n, v in ipairs({ { 0, 1 }, { 0, 2 }, { 0, 3 }, { 2, 4 }, { 2, 4 } }) do  -- { first page, $12 at the shot }
  SCENES["credits_" .. n] = { state = 0x27, hook = { 0x82DA2B, { 0x12, v[1] }, { 0x10, v[1] * 2 } }, page = { 0x12, v[2] } }
end
for n = 0, 2 do
  SCENES["prologue_" .. n + 1] = { state = 0x2E, ram = { { PLAYERS, 1 } }, hook = { 0x82E491, { 0x12, n & 2 } },
    page = { 0x12, n + 1 } }
end
for n = 0, 5 do
  SCENES["map_" .. n + 1] = { state = 0x19, ram = { { STAGE, n }, { FLAGS, 1 } } }
  SCENES["battle_" .. n + 1] = { state = 0x0D, ram = { { STAGE, n }, { PLAYERS, 1 }, { CHAR + 2, 1 }, { CHAR + 4, 2 },
    { CHAR + 6, 3 } } }
end
-- The status bar's portrait frames are drawn from each player's health ($3E of the player's task); below 1 it says OUT.
SCENES.battle_out = { state = 0x0D, ram = SCENES.battle_1.ram, hook = { 0x82967C, { 0x3E, 0 } }, page = { 0x3E, 0 } }
for n = 0, 1 do  -- characters 1-4, then 5-8, each with its name
  SCENES["stars_" .. n + 1] = { state = 0x21, ram = { { MENU, 2 }, { PLAYERS, 4 }, { WINS_NEEDED, 5 }, { WINNER, 1 },
    { CHAR, 4 * n }, { CHAR + 2, 4 * n + 1 }, { CHAR + 4, 4 * n + 2 }, { CHAR + 6, 4 * n + 3 },
    { STARS, 1 }, { STARS + 2, 2 }, { STARS + 4, 3 } } }
end
SCENES.stars_full = { state = 0x21, ram = { { MENU, 2 }, { PLAYERS, 4 }, { WINS_NEEDED, 5 }, { WINNER, 0 },  -- the most
  { CHAR, 2 }, { CHAR + 2, 1 }, { CHAR + 4, 5 }, { CHAR + 6, 4 },
  { STARS, 4 }, { STARS + 2, 4 }, { STARS + 4, 4 }, { STARS + 6, 4 } } }

-- Stage clear: { line's random value, stage, character }. The game accepts only some values per character and stage
-- ($82:D82D, $82:D87A) and draws again otherwise; mark = the draw was accepted.
for name, v in pairs({
  yatta = { 0, 0, 1 }, kacchai = { 5, 1, 1 }, tsugimo = { 1, 2, 1 }, makenai = { 4, 3, 1 }, perfect = { 2, 0, 1 },
  kantan = { 6, 4, 1 }, yarii = { 7, 1, 1 }, bravo = { 8, 5, 1 }, kachimakuru = { 3, 2, 1 }, cockdoodle = { 9, 3, 0 },
  ningen = { 0x0B, 0, 6 },
}) do
  SCENES["clear_" .. name] = { state = 0x25, ram = { { STAGE, v[2] }, { CHAR, v[3] } },
    hook = { 0x82D808, ram = { { RANDOM, v[1] } } }, mark = 0x82D81A }
end
-- Special endings: the stage 6 clear screen turns into them. FLAGS bit 2 picks the "true champion" page.
for n, scroll in ipairs({ 0xFFB0, 0x30, 0xB0, 0x130 }) do
  SCENES["secret_" .. n] = { state = 0x25, ram = { { STAGE, 5 } }, page = { 0x24, n - 1 },
    hook = { 0x82D47E, { 0x24, n - 1 }, ram = { { SCROLL_Y, scroll } } } }
end
SCENES.champion = { state = 0x25, ram = { { STAGE, 5 }, { FLAGS, 4 } }, hook = { 0x82D47E, { 0x24, 0 } }, page = { 0x24, 0 } }

local sc = SCENES[SCENE or ""]
if SCENE and SCENE ~= "" and not sc then error("warp.lua: no scene " .. tostring(SCENE)) end
local menuUp, warped, marked, battleFrames = false, false, false, 0
local task, last, lastState
local held, screen, flowState, spaceOpen = 0, 0

-- Safe point: the title task's "menu is up, waiting for a button" handler. Earlier, the title is still loading and
-- fading, and the next scene comes up with half its tiles.
L.on_exec(0x82C3EE, 0x82C3EE, function() menuUp = true end)
if sc and sc.hook then
  L.on_exec(sc.hook[1], sc.hook[1], function()
    if not warped then return end
    task = 0x7E0000 + emu.getState()["cpu.d"]
    for i = 2, #sc.hook do poke16(task + sc.hook[i][1], sc.hook[i][2]) end
    for _, p in ipairs(sc.hook.ram or {}) do poke16(p[1], p[2]) end
  end)
end
if sc and sc.mark then
  L.on_exec(sc.mark, sc.mark, function() marked = marked or warped end)
end

local function reached()
  if not warped or emu.read(SCENE_FLAG, mem) ~= SCENE_VAL then return false end
  if sc.page and not (task and peek16(task + sc.page[1]) == sc.page[2]) then return false end
  return marked or not sc.mark
end

L.on_frame(function(n)
  local state = peek16(STATE)
  if EXPLORE and state ~= lastState then
    L.log(string.format("state %02X frame %d", state, n))
    lastState = state
  end
  if WIN then
    battleFrames = state == BATTLE and battleFrames + 1 or 0
    if battleFrames == 180 then
      poke16(WINNER, WIN - 1)
      poke16(STATE, BATTLE_END)
    end
  end
  if SPACE and menuUp and not spaceOpen then
    poke16(FLAGS, peek16(FLAGS) | 1)
    spaceOpen = true
  end
  -- Once per screen, when it has settled, then every 5 seconds: the same screens on both ROMs, whatever their timing.
  if FLOW then
    held = state == flowState and held + 1 or 0
    flowState = state
    if held == 100 then screen = screen + 1 end
    if held % 300 == 100 or held == 250 then  -- 250: a stage clear has faded in and shows its cheer line
      L.shot(string.format("s%03d_%02X_%05d.png", screen, state, held))
    end
  end
  if sc and menuUp and not warped then
    for _, p in ipairs(sc.ram or {}) do poke16(p[1], p[2]) end
    poke16(STATE, sc.state)
    for _, k in ipairs(sc.keys or {}) do
      local spec, frames = k:match("(%S+) (%d+)")
      L.press(spec, tonumber(frames))
    end
    warped = true
    L.log("WARP " .. SCENE .. " frame " .. n)
  end
  if sc and SCENE_FLAG then
    local ok = reached()
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. n)
      last = ok
    end
  end
end)
