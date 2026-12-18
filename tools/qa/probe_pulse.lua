-- probe_pulse.lua - heartbeat every 100 frames to f2000 (liveness map)
L.on_frame(function(f)
  if f > 2000 or f % 100 ~= 0 then return end
  L.log(string.format("PL f%d", f))
end)
