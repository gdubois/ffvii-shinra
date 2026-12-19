-- probe_epscope.lua: per-frame census of the candidate episode-window words, so an
-- episode-scoped guard predicate can be chosen from observed transitions instead of
-- guessed. Logs frame, cutscene clock, beat-state, episode-mode and command-menu
-- words every frame; the analysis windows the episode span (menu FFFF run) and looks
-- for words whose true-window is contained in it and false outside.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r16(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256
end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w8(a, v) mem[off(a)] = v end
local CLK, ST, EP, MENU, MODE = 0x80051568, 0x80095DD4, 0x8009C560, 0x800F3896, 0x800F7DAA
local ENT, AMP, PADW = 0x800F1EB8, 0x800F1EBC, 0x80062D78
-- Episode-window shot hook: with SHOT_EVERY > 0 and EP_SHOT_LO/HI set, grab a
-- frame inside the window so a video of the cinematic can be assembled off-run.
local SHOT_EVERY = SHOT_EVERY or 0
local SHOT_LO = tonumber(os.getenv("EP_SHOT_LO") or "0")
local SHOT_HI = tonumber(os.getenv("EP_SHOT_HI") or "0")
-- The four-circle limit recipe needs the party bars full (the menu builder gates
-- the LIMIT row on them); poke 0xFF into all three at the first battle frame,
-- the way probe_limcin does, so the route's circles can reach the cinematic.
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local poked = false
L.on_frame(function(n)
  if not poked and r16(MODE) == 2 then
    poked = true
    for _, p in ipairs(P) do w8(p + 0x0F, 0xFF) end
    L.log(string.format("BAT f%d bars poked", n))
  end
  L.log(string.format(
    "S f%d clk=%08X st=%04X ep=%04X menu=%08X mode=%04X ent=%08X amp=%08X pad=%04X",
    n, r32(CLK), r16(ST), r16(EP), r32(MENU), r16(MODE), r32(ENT), r32(AMP), r16(PADW)
  ))
  if SHOT_EVERY > 0 and n >= SHOT_LO and n <= SHOT_HI and (n - SHOT_LO) % SHOT_EVERY == 0 then
    L.shot(string.format("ep%06d.png", n))
  end
end)