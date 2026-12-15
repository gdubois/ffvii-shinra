-- probe_clkamp_watch.lua: --debugger write-watch on the clock word 0x80051568.
-- Every CPU store to the word pauses the emulator; log the writer's PC for the
-- first 30 hits, then finish. Run with emu.py --debugger (interpreter).
local n = 0
L.on_write(0x80051568, 0x80051568, function(addr, width, cause)
  n = n + 1
  if n <= 30 then
    L.log(string.format("W%08x pc=%08x w=%d f=%d", addr, L.pc(), width, L.frame))
  end
  if n == 30 then L.log("WDONE"); L.finish(0) end
end)
L.on_frame(function(f)
  if f == 1 then L.log("F1") end
end)