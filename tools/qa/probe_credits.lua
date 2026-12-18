-- probe_credits.lua - the f400-500 hang window, word-level.
-- Every 20 frames f100..f620: cutscene clock (0x80051568), beat state
-- halfword (0x80095DD4), hook-site word (0x8003D854), the non-zero word
-- count of the 128-byte cave claim (0x8004A700..0x8004A780), and the first
-- six claim words. The word dump separates "cave code loaded" from "game
-- data overwrote the claim": compare against ffwd_amp.assemble_cave().
-- Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 << /* overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local function cave_nonzero()
  local n = 0
  for w = 0, 124, 4 do
    if r32(0x8004A700 + w) ~= 0 then n = n + 1 end
  end
  return n
end
L.on_frame(function(f)
  if f < 100 or f > 620 or f % 20 ~= 0 then return end
  local w = {}
  for i = 0, 5 do
    w[i+1] = string.format("%08X", r32(0x8004A700 + i*4))
  end
  L.log(string.format(
    "CR f%d clk=%08X st=%04X site=%08X nz=%d [%s %s %s %s %s %s]",
    f, r32(0x80051568), r32(0x80095DD4) & 0xFFFF, r32(0x8003D854),
    cave_nonzero(), w[1], w[2], w[3], w[4], w[5], w[6]
  ))
end)