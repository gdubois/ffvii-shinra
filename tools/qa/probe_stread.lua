-- probe_stread.lua: CPU-side read observer on the beat-state word
-- 0x80095DD4 in [WLO, WHI): logs every reader PC. Host-pointer probes see
-- 0002 every frame; if the cave's lhu (cave+0xC) never appears here, the
-- emulated load faults or is skipped and the guard can never see the word.
local ADDR = 0x80095DD4
local WLO, WHI = tonumber(_G.FFWD_WLO) or 19000, tonumber(_G.FFWD_WH) or 19003
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
L.on_read(ADDR, ADDR + 1, L.safe(function(addr, width)
  if L.frame >= WLO and L.frame < WHI then
    local o = addr - 0x80000000
    L.log(string.format("RD f%d pc=%08X w=%d val=%04X",
      L.frame, L.pc(), width or 0, mem[o] + mem[o + 1] * 256))
  end
end))