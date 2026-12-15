-- probe_ep_nb.lua -- neighbor sampling around the episode-end state transition:
-- distinguishes a single halfword store from a block (DMA/copy) overwrite of the
-- struct around 0x80095DD4.
--   emu.py ... --script tools/qa/probe_ep_nb.lua [--var NB_FROM=3860 --var NB_TO=3890]
local ffi = require("ffi")
local mem16 = ffi.cast("uint16_t*", PCSX.getMemPtr())
local function rd16(a) return mem16[math.floor((a - 0x80000000) / 2)] end
local FROM = NB_FROM or 3860
local TO = NB_TO or 3890
local ADDRS = { 0x80095DC0, 0x80095DD0, 0x80095DD4, 0x80095DD8, 0x80095DDC, 0x80095DE0 }
L.on_frame(function(f)
  if f < FROM or f > TO then return end
  local parts = {}
  for _, a in ipairs(ADDRS) do parts[#parts + 1] = string.format("%04X", rd16(a)) end
  L.log(string.format("f%d %s", f, table.concat(parts, " ")))
end)