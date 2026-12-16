local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a) local o = off(a) return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216 end
local function r16(a) local o = off(a) return mem[o] + mem[o+1]*256 end
L.on_frame(function(f)
  if f == 2000 then
    L.log(string.format("F%d hooksite=%08x delayslot=%08x cave0=%08x",
      f, r32(0x8003D854), r32(0x8003D858), r32(0x8004B97C)))
  end
  if f >= 3600 and f <= 5000 and f % 100 == 0 then
    L.log(string.format("F%d pad=%04x st=%04x clk=%08x",
      f, r16(0x80062D78), r16(0x80095DD4), r32(0x80051568)))
  end
end)