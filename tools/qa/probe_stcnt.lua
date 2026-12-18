-- probe_stcnt.lua: read the ST_CHECK cave's guard-view word (0x8004A778)
-- per frame during the episode window. The frame-boundary probes read the
-- beat state as 0002 in-episode while the hooked build's guard took the skip
-- path; this word is what the guard's own lhu saw at store time.
local CNT = 0x8004A77C
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
L.on_frame(function()
  local f = L.frame
  if f >= 18700 and f <= 19400 and f % 50 == 0 then
    L.log(string.format("CNT f%d %08X", f, r32(CNT)))
  end
  if f == 18800 then
    local parts = {}
    for i = 0, 15 do
      parts[#parts + 1] = string.format("%08X", r32(0x8004A700 + i * 4))
    end
    L.log("CAVE " .. table.concat(parts, " "))
  end
end)