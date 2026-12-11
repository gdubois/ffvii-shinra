-- probe_ffwd_speed.lua -- pace diagnostic: interpreter-mode frame throughput with NO watchpoints.
-- Same recipe pokes as the cutwriter probe (mode=2 Wait, gauge top-ups) so the scenario matches,
-- but no L.on_write, to tell "interpreter baseline is slow" apart from "watchpoint hits stall the
-- emulator". Logs every 50 frames; finishes at 1200 (past the f840 stall point of the real run).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local MODE = 0x800F7DAA
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local CONFIRM = 3568
L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  if n % 50 == 0 then L.log("F " .. n) end
  if n >= 1200 then L.finish(0) end
end))
