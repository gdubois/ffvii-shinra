-- Cold-boot --debugger viability probe (ffwd revival: the one untested runtime axis).
-- Every prior --debugger run used --state-in (skipping BIOS/boot) and froze on restored
-- field/battle states (f2 on d3_battle, f2200 on d3_junon). This cold-boots Disc 1 fresh
-- under the interpreter to answer two questions before any full trace is worth funding:
--   (a) does the interpreter survive a fresh boot + opening at all - i.e. is the freeze
--       state-restore-specific, or interpreter-general (which would kill every trace variant)?
--   (b) does the write-watchpoint mechanism fire on this ROM (init writes to the cutscene
--       display array at 0x800782F4, seen at f2 in the blocked d3_battle trace)?
-- Heartbeat every 30 frames so a freeze's last line localises it; distinct writer PCs
-- are logged once each (a per-frame writer would otherwise flood the log).
local LO, HI = 0x800782F4, 0x80078388
local seen = {}
L.on_write(LO, HI, function(addr)
  local pc = L.pc()
  if not seen[pc] then
    seen[pc] = true
    L.log(string.format("W f%d pc=%08X addr=%08X", L.frame, pc, addr))
  end
end)
L.on_frame(function(n)
  if n == 1 or n % 30 == 0 then L.log(string.format("F %d", n)) end
end)