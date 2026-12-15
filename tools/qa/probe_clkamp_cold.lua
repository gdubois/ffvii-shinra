-- probe_clkamp_cold.lua: cold-boot check that the edit-7 hook fires on the current
-- build (no --state-in: a stale state's RAM image clobbers the patched exe text).
-- Logs the cave counters D_ENT/D_GATE/D_TO at 0x8004BB78 and the clock slope.
local last = nil
L.on_frame(function(f)
  local rd = function(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end
  if f % 100 == 0 then
    L.log(string.format("f%d clk=%08x ent=%d gate=%d to=%d", f, rd(0x80051568),
      rd(0x8004BB78), rd(0x8004BB7C), rd(0x8004BB80)))
  end
  if f == 1 then last = nil end
end)
