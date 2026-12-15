-- probe_ep_ptr.lua -- pointer provenance by RAM diff at the episode-end transition.
-- The state=4 store to 0x80095DD4 is pointer-resident (no direct form in any module):
-- some RAM word must hold the pointer (or a derived address) the store loads from.
-- Scans RAM for words == 0x80095DD4 (and for any word whose value is 0x80095DD0..0x80095DE0,
-- catching base+offset forms) at three frames around the transition and logs the sets, so a
-- pointer word that appears just before the write identifies the writer's pointer source.
--   emu.py ... --script tools/qa/probe_ep_ptr.lua --var PTR_FRAMES=3850,3870,3876
local ffi = require("ffi")
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd32(a) return mem32[math.floor((a - 0x80000000) / 4)] end
local FRAMES = {}
for w in string.gmatch(PTR_FRAMES or "3850,3870,3876", "[^,]+") do FRAMES[#FRAMES + 1] = tonumber(w) end
local LO, HI = 0x80000000, 0x80200000
local function scan(tag)
  local hits = {}
  for a = LO, HI - 4, 4 do
    local w = rd32(a)
    if w >= 0x80095DD0 and w <= 0x80095DE0 then
      hits[#hits + 1] = string.format("%08X:%08X", a, w)
    end
  end
  L.log(string.format("%s n=%d %s", tag, #hits, table.concat(hits, " ")))
end
local done = {}
L.on_frame(function(f)
  for _, fr in ipairs(FRAMES) do
    if f == fr and not done[fr] then
      done[fr] = true
      scan(string.format("f%d", fr))
    end
  end
end)