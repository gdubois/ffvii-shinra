-- probe_caveexec.lua - trace every executed PC inside the amplifier cave
-- (0x8004A700..0x8004A780) straight to a file with io.flush per hit: the
-- driver's L.log buffers in Support.File and dies with a killed run, so a
-- hang leaves no trace that way. The last lines at kill time are the hang
-- site (Session 22: census/stview builds freeze before frame 25).
local f = io.open(OUT .. "caveexec.txt", "w")
L.on_exec(0x8004A700, 0x8004A780, function(pc)
  f:write(string.format("%08X\n", pc))
  f:flush()
end)
