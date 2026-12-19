-- probe_ivt.lua: dump the runtime IVT once (VBlank handler address for the
-- post-set-phase hook door). Read-only main RAM; vectors are installed at boot.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 * overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
L.on_frame(function(f)
  if f ~= 300 then return end
  for vec = 0x80, 0x180, 0x10 do
    L.log(string.format("IVT %04X -> %08X", vec, r32(0x80000000 + vec)))
  end
  -- the IRQ0 vector's first words are the handler prologue (or a trampoline
  -- to it): dump enough to decode the jump and the save sequence
  for w = 0, 15 do
    L.log(string.format("IRQ0 %08X -> %08X", 0x80000080 + w * 4, r32(0x80000080 + w * 4)))
  end
  -- run out the frames
end)
