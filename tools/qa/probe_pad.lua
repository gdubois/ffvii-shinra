-- probe_pad.lua: locate the guest-side pad register and button bits (#2's gate).
-- Hooks I/O reads/writes in the two candidate regions (the boot exe's 0x1F801088
-- cluster and the 0x1F800000 words BATTLE.X copies per entity) and logs every hit
-- with all callback args, so a value-carrying breakpoint reveals the bits.
-- Route holds l1/r1/start/circle in windows after frame 900 (see the run command).
local function dump(...)
  local parts = {}
  for i = 1, select("#", ...) do parts[#parts + 1] = tostring((select(i, ...))) end
  return table.concat(parts, " ")
end
L.on_read(0x1F800000, 0x1F800010, L.safe(function(...)
  L.log(string.format("RD %d %s", L.frame, dump(...)))
end))
L.on_read(0x1F801040, 0x1F801090, L.safe(function(...)
  L.log(string.format("RD %d %s", L.frame, dump(...)))
end))
L.on_write(0x1F800000, 0x1F801100, L.safe(function(...)
  L.log(string.format("WR %d %s", L.frame, dump(...)))
end))
L.on_frame(L.safe(function(n)
  if n == 1500 then L.finish(0) end
end))
