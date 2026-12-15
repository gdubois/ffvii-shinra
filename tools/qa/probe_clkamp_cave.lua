-- probe_clkamp_cave.lua: read the shipped L1+R1 hook's debug counters (cave blob at
-- CAVE+508: D_ENT entries, D_GATE gated entries, D_TO pad timeouts) every 300 frames
-- across the episode. Tells a dead hook
-- (D_ENT=0) from a dead chord read (D_TO climbing) from a dead gate (D_ENT
-- climbing, D_GATE=0).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local DATA = 0x8004BB78  -- old ffwd_skip counter blob: LIVE game data at runtime
                         -- (qa_nav1, 2026-12-15); the counters are gone with it
L.on_frame(L.safe(function(n)
  if n >= 3000 and n <= 4800 and n % 300 == 0 then
    L.log(string.format("CAVE %d D_ENT=%d D_GATE=%d D_TO=%d", n,
                        r32(DATA), r32(DATA + 4), r32(DATA + 8)))
  end
end))