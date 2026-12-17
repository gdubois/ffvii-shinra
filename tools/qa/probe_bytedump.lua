-- probe_bytedump.lua: dump guest RAM bytes in address order at the ffwd hook site
-- and cave, so the on-RAM byte order can be compared against tools/ffwd_skip.py's
-- module bytes without guessing the emulator's host-order conventions.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function dump(name, addr, n)
  local parts = {}
  for i = 0, n - 1 do parts[i + 1] = string.format("%02x", mem[addr - 0x80000000 + i]) end
  L.log(string.format("BYTEDUMP %s %#x %s", name, addr, table.concat(parts)))
end
local done = false
L.on_frame(function(f)
  if done then return end
  if f >= 600 then
    done = true
    dump("hook", 0x8003d854, 8)
    dump("cave", 0x80062390, 16)
    dump("clkword", 0x80051568, 4)
    dump("state", 0x80095DD4, 4)
  end
end)