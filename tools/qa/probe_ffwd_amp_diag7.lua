-- probe_ffwd_amp_diag7.lua: hardware write-breakpoint on the clock word
-- (0x80051568) - the writer's PC comes straight from the emulator, no cave,
-- no injection, immune to state-restore reverts. Needs emu.py --debugger
-- (debugger + interpreter). fn(addr, width, cause); PC via L.pc().
local n_writes = 0
L.on_write(0x80051568, 0x80051568, function(addr, width, cause)
  n_writes = n_writes + 1
  if n_writes <= 50 or n_writes % 1200 == 0 then
    L.log(string.format("W #%d pc=%08x width=%d", n_writes, L.pc(), width))
  end
end)
L.on_frame(function(n)
  if n % 120 == 0 then L.log(string.format("S %d writes=%d", n, n_writes)) end
  if n == (END_AT or 600) then L.finish(0) end
end)
