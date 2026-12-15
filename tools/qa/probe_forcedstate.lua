-- probe_forcedstate.lua: mechanism proof for the ffwd hook's gate, arena-free.
-- The hook (tools/ffwd_skip.py edit 7) amplifies the cutscene clock 0x80051568 by K
-- per dispatcher entry only while the beat state word 0x80095DD4 is nonzero. On this
-- host no real episode is reachable quickly (the opening is wall-clock paced), so this
-- probe forces the state word to 2 every frame (byte-safe hw writes) and lets
-- probe_chord's reactive window and clk logging run against the forced gate:
-- chord held -> clk should advance ~K+1 per dispatch entry; chord released -> retail.
-- Diagnostic only: a forced state with no episode script behind it is NOT a safety
-- proof; the episode-completeness bar still needs a real episode.
--
-- VERDICT (2026-12-15, work/qa_forcest_1): forcing state=2 over the idle opening HANGS
-- the scene machine - clk freezes on a garbage word then goes to 0 and the run only
-- ends on emu.py's timeout. The game consumes the word: it is set only when a real
-- episode opens, which is exactly why the hook gates on it. External forcing is
-- therefore unusable as a mechanism proof; amplification evidence must come from a
-- real episode (or from the unit-level cave simulation, tools/tests/test_ffwd_skip.py).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local STATE = 0x80095DD4
L.on_frame(function(f)
  local o = off(STATE)
  mem[o] = 2
  mem[o + 1] = 0
end)