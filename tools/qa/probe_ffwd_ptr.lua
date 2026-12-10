-- probe_ffwd_ptr.lua -- find the runtime function pointer the engine uses to call the
-- battle tick: any data word in RAM inside [0x800A3828, 0x800A38F8) is a candidate entry.
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local done = false
L.on_frame(function()
  if done or L.frame < 20640 then return end
  done = true
  local n = 0
  for off = 0, 0x200000 - 4, 4 do
    local w = hw32[math.floor(off / 4)]
    if w >= 0x800A3828 and w < 0x800A3900 then
      L.log(string.format("PTR %08X %08X", 0x80000000 + off, w))
      n = n + 1
      if n > 40 then L.log("TRUNCATED"); break end
    end
  end
  L.log(string.format("SCAN DONE hits=%d", n))
  L.finish(0)
end)
