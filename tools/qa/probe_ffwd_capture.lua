-- probe_ffwd_capture.lua: intermediate-state capture for the cutscene-writer trace.
-- The writer trace (probe_ffwd_cutwriter.lua) needs emu.py --debugger, but on d3_junon the
-- battle hard-freezes at ~f2200 under the interpreter (history qa_ffwd_rerun/nowp) - long
-- before the ~f3568 limit episode. The cold-boot finding (docs/ffwd-re-findings.md) shows the
-- freeze is Junon-specific, so this probe runs the qa_ffwd_clock recipe (gauge pokes, mode=2
-- Wait, four circles via route_ffwd_clock) under JIT - which passes f2200 and reaches the
-- episode - and saves the emulator state just after the fourth circle confirms the limit
-- (~f3574) and the cutscene begins. probe_ffwd_capture_trace.lua then restores a saved state
-- under --debugger, skipping the f1200-f2200 deceleration/freeze region entirely, so the
-- cutscene code runs and its display writers can be caught.
-- Vars: CAP1/CAP2/CAP3 (save frames), CONFIRM (fourth-circle frame), STOP (end frame).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MODE = 0x800F7DAA
local CONFIRM = tonumber(CONFIRM or 3568)
local CAP = {tonumber(CAP1 or 3580), tonumber(CAP2 or 3600), tonumber(CAP3 or 3650)}
local STOP = tonumber(STOP or 3700)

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
  for _, c in ipairs(CAP) do
    if n == c then
      L.save_state(OUT .. string.format("d3_cap%d.state", c))
      L.log(string.format("CAPTURED %d at frame %d", c, n))
    end
  end
  if n == STOP then
    L.log(string.format("END captures=%s", table.concat(CAP, ",")))
    L.finish(0)
  end
end))