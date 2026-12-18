-- probe_modbase.lua - dump the module region head at runtime so the .X file
-- offset can be matched back (base anchor). Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 << /* overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local done = false
L.on_frame(function(f)
  if done or f < 1500 then return end
  done = true
  for a = 0x800A0000, 0x800A00FC, 4 do
    L.log(string.format("MB %08X %08X", a, r32(a)))
  end
  for a = 0x800A1150, 0x800A116C, 4 do
    L.log(string.format("MT %08X %08X", a, r32(a)))
  end
  L.log(string.format("DONE f%d", f))
end)
