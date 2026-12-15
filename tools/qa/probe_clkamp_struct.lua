-- probe_clkamp_struct.lua: the hooked dispatcher is dead code, so identify the
-- live engine structurally: dump the clock struct 0x80051548..0x8005156C (the
-- dead dispatcher's callback table + clock), every main-RAM slot that holds a
-- pointer to 0x80051568 or 0x80051548, and the exception vector window
-- 0x80000080..0x80000200 (the Vblank handler pointer, if the kernel keeps one
-- in RAM).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())

local function rd32(o)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

L.on_frame(L.safe(function(n)
  if n ~= 3600 then return end
  for a = 0x80051548, 0x80051568, 4 do
    L.log(string.format("ST %08x %08x", a, rd32(a - 0x80000000)))
  end
  for a = 0x80000080, 0x800001FF, 4 do
    L.log(string.format("VEC %08x %08x", a, rd32(a - 0x80000000)))
  end
  local want = { [0x80051568] = "clkptr", [0x80051548] = "baseptr" }
  for o = 0, 0x200000 - 4, 4 do
    local v = rd32(o)
    local tag = want[v]
    if tag then L.log(string.format("PTR %08x %s", 0x80000000 + o, tag)) end
  end
  L.log("PTRDONE")
end))