-- probe_vec.lua - log the live exception vector table (0x80000080..0x800001FC)
-- once, every 500 frames: the game installs its own handlers, and the
-- VBlank-clobber census needs the handler address the vectors point at.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local first = true
L.on_frame(function(f)
  if f % 500 ~= 0 then return end
  if not first then return end
  first = false
  local parts = {}
  for a = 0x80000080, 0x800001FC, 4 do
    local v = r32(a)
    if v ~= 0 then parts[#parts + 1] = string.format("%08X:%08X", a, v) end
  end
  L.log("VEC " .. table.concat(parts, " "))
end)
