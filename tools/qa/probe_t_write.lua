-- traceclk_write: only write hook
local CLK = 0x80051568
local n = 0
L.on_write(CLK, CLK, function() n = n + 1 end)
L.on_frame(function(f) if f % 300 == 0 then L.log(string.format("f%d wr=%d", f, n)) end end)
