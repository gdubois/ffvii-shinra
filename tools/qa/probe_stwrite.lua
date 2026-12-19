-- probe_stwrite.lua: write-observer on the st_check diagnostic word
-- 0x8004A780: logs writer PC and stored value in [WLO, WHI). If the writer
-- is the cave's st store (exe-relative cave+0x14), the tested value really
-- is what the guard sees; if not, the store landed elsewhere (base register
-- wrong) and the word holds game data.
local LO, HI = 0x8004A780, 0x8004A783
local WLO, WHI = tonumber(_G.FFWD_WLO) or 19000, tonumber(_G.FFWD_WH) or 19010
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
L.on_write(LO, HI, L.safe(function(addr, width)
  if L.frame >= WLO and L.frame < WHI then
    L.log(string.format("SW f%d addr=%08X w=%d pc=%08X now=%08X",
      L.frame, addr, width or 0, L.pc(), r32(LO)))
  end
end))