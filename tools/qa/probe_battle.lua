-- probe_battle.lua: battle-region equivalence trace for the amp hook.
-- Heartbeat words every 30 frames plus the cutscene clock and beat state
-- every 300 frames: a hooked build must produce byte-identical lines to the
-- hook-free control outside an episode (the skip path is the retail store).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw = ffi.cast("uint16_t*", mem)
local function hi(a) return (a - 0x80000000) / 2 end
local function r32(a)
  local o = a - 0x80000000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
L.on_frame(function(n)
  if n == 1 or n % 30 == 0 then
    L.log(string.format("F %d mode=%04x menu=%04x pause=%04x",
      n, hw[hi(0x800F7DAA)], hw[hi(0x800F3896)], hw[hi(0x800F7DE8)]))
  end
  if n % 300 == 0 then
    L.log(string.format("C %d clk=%08X st=%04X", n, r32(0x80051568), hw[hi(0x80095DD4)]))
  end
end)