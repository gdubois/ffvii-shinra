-- probe_limitstate.lua: read the limit-gating words of a restored state to tell a
-- forced (artifact) limit state from a legitimately earned one. Party structs:
-- Cloud 0x8009C738, Barret 0x8009C7BC, Tifa 0x8009C840 (stride 0x84);
-- +0x0E hw limit level, +0x0F b limit bar, +0x22 hw learned-skills mask,
-- +0x36 b level (cheat duplicate); entity slot-1 gauge 0x800F5E6A.
-- A forced state shows bar 0xFF + skills 0x02DB/0x0001 with a level the XP cannot
-- have earned; an earned state shows a natural bar and skills mask.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function rhw(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
L.on_frame(function(f)
  if f % 60 ~= 0 then return end
  for i, p in ipairs(P) do
    L.log(string.format("P%d lvl=%04X bar=%02X sk=%04X lvl2=%02X",
      i, rhw(p + 0x0E), r8(p + 0x0F), rhw(p + 0x22), r8(p + 0x36)))
  end
  L.log(string.format("G ent=%02X", r8(0x800F5E6A)))
  if f >= 300 then L.finish(0) end
end)