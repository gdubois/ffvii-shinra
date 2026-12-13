local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
L.on_frame(function(n)
  if n == 100 then
    mem[off(0x8004BB84)] = 0x5A
    L.log(string.format("scratch: wrote 5A at 8004BB84, readback %02x", mem[off(0x8004BB84)]))
    for _, a in ipairs({0x80090000, 0x800A0000, 0x800F0000, 0x80070000}) do
      mem[off(a)] = 0xA5
      L.log(string.format("alt %08x: wrote A5, readback %02x", a, mem[off(a)]))
    end
  end
  if n == 120 then L.finish(0) end
end)
