-- probe_setlimit.lua: put every party limit bar full (struct +0x0F and the entity
-- gauge bytes), set ATB mode back to Wait (2) so the command menu opens and holds,
-- then just watch: the driver's shots capture the command window with the LIMIT row
-- present so a route can navigate to it by exact key presses.
-- Words: menu 0x800F3896, pause 0x800F7DE8 (bit0 clock frozen), ATB mode 0x800F7DAA,
-- actor 0x800F39E0. Party structs 0x8009C738 stride 0x84; gauges 0x800F5E6A/9E/D2.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE, ACTOR = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x800F39E0

local forced, flipped = false, false
L.on_frame(L.safe(function(n)
  if n == 100 or (not flipped and n > 100) then
    flipped = true
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and n % 60 == 0 then
    if not forced then forced = true; L.log("FORCED bars full at frame 200") end
    for i = 0, 2 do
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
      mem[off(GAUGE[i + 1])] = 0xFF
    end
  end
  if n % 30 == 0 then
    L.log(string.format("F %d menu=%04x pause=%04x mode=%04x actor=%08x bar=%02x%02x%02x",
      n, r16(MENU), r16(PAUSE), r16(MODE), r32(ACTOR),
      r8(PARTY + 0x0F), r8(PARTY + STRIDE + 0x0F), r8(PARTY + 2 * STRIDE + 0x0F)))
  end
end))
