-- probe_skip3.lua: characterize the five per-frame battle words at 0x800F50B0..C
-- (the ones the kernel writes every frame while an animation plays) and check
-- whether the route's Start press perturbs them.
--   S  per-frame: the five words + menu + pause
--   W  every write to the five words, with the value read back at hook time
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local hw = ffi.cast("uint16_t*", mem)
local function wi(a) return (a - 0x80000000) / 4 end
local function hi(a) return (a - 0x80000000) / 2 end

local ADDRS = {0x800F50B0, 0x800F50B4, 0x800F50B8, 0x800F50BC}

L.on_write(0x800F50B0, 0x800F50BC, L.safe(function(addr, width, cause)
  local off = (addr - 0x80000000)
  local v = w[off / 4]
  L.log(string.format("W f%d %08x pc=%08x val=%08x", L.frame, addr, PCSX.getRegisters().pc, v))
end))

L.on_frame(L.safe(function(n)
  if n < 24100 or n > 24900 then return end
  local vals = {}
  for _, a in ipairs(ADDRS) do vals[#vals + 1] = string.format("%08x", w[wi(a)]) end
  L.log(string.format("S %d %s menu=%04x pause=%04x", n, table.concat(vals, " "),
    hw[hi(0x800F3896)], hw[hi(0x800F7DE8)]))
end))
