-- probe_frames.lua - write every frame number straight to a file with io.flush
-- (L.log buffers in Support.File and dies with a killed run). Used to tell a
-- frozen emulator from a slow one during the f400+ throughput collapse.
local f = io.open(OUT .. "frames.txt", "w")
L.on_frame(function(n)
  f:write(tostring(n) .. "\n")
  f:flush()
end)
