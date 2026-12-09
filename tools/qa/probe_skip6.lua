-- probe_skip6.lua: catch the animation-END writer (the zeroing of the 0x800F50B0-C
-- cluster at the animation's natural end) plus every write to the cluster with
-- value and PC. Aligned 16-byte range: unaligned ranges segfault the debugger at
-- boot on this box (docs/skill-gotchas.md).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local function wi(a) return (a - 0x80000000) / 4 end

L.on_write(0x800F50B0, 0x800F50C0, L.safe(function(addr, width, cause)
  L.log(string.format("W f%d %08x pc=%08x val=%08x", L.frame, addr,
    PCSX.getRegisters().pc, w[wi(addr)]))
end))