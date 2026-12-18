-- probe_cbtbl.lua - dump the dispatcher callback table (0x80051548, 8 slots)
-- once the battle clock is live (first frame with 0 < clk < 0x100000), plus
-- the beat-state/EP words, so each callback can be disassembled statically.
-- Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 << /* overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local done = false
L.on_frame(function(f)
  if done then return end
  local clk = r32(0x80051568)
  if not (clk > 0 and clk < 0x100000) then return end
  done = true
  for i = 0, 7 do
    L.log(string.format("CB %d %08X", i, r32(0x80051548 + i * 4)))
  end
  L.log(string.format("ST %08X EP %08X CLK %08X", r32(0x80095DD4), r32(0x8009C560), clk))
  L.log(string.format("DONE f%d", f))
end)
