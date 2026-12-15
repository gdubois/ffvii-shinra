-- traceclk_exec: only exec hook
local n = 0
L.on_exec(0x8003D854, function() n = n + 1 end)
L.on_frame(function(f) if f % 300 == 0 then L.log(string.format("f%d exec=%d", f, n)) end end)
