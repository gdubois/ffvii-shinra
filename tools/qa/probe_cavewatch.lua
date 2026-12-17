-- probe_cavewatch.lua: read+write watch over the ffwd skip cave span.
-- The shipped exe holds zero padding at 0x80062390..0x8006240F; any hit here
-- means game code reads or writes into the 128 bytes the hook claims. The
-- static side of the same question is work/qa_cavefree_* and the psxkit.cave
-- census; this probe is the runtime side (mid-episode restore, interpreter).
local LO, HI = 0x80062390, 0x8006240F
L.on_read(LO, HI, function(addr, width, cause)
  L.log(string.format("R %08x w=%d pc=%08x f=%d", addr, width, L.pc(), L.frame))
end)
L.on_write(LO, HI, function(addr, width, cause)
  L.log(string.format("W %08x w=%d pc=%08x f=%d", addr, width, L.pc(), L.frame))
end)
L.on_frame(function(f)
  L.log(string.format("f%d", f))
end)