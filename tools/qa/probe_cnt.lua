-- QA probe: read the ffwd cave's DEBUG run counters (entries, redone store,
-- released/timeout, pumped) every 60 frames.
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd(a) return hw32[math.floor((a - 0x80000000) / 4)] end
local CNT = 0x800D170C
L.on_frame(function()
  if L.frame % 60 ~= 0 then return end
  L.log(string.format("F %d ent=%u store=%u rel=%u pump=%u",
    L.frame, rd(CNT), rd(CNT + 4), rd(CNT + 8), rd(CNT + 12)))
end)