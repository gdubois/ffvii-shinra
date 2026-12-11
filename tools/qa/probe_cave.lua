-- QA probe: dump the ffwd hook's cave region (0x800D152C, 512 B) at fixed frames.
-- If the game treats the "zero padding" as scratch at runtime, the cave's own code
-- words change between dumps and the next hook entry jumps into garbage.
local ffi = require("ffi")
local base = ffi.cast("uint8_t*", PCSX.getMemPtr()) + (0x800D152C - 0x80000000)
local FRAMES = {3000, 12000, 20000, 26000}
local done = {}
L.on_frame(function()
  for _, f in ipairs(FRAMES) do
    if not done[f] and L.frame >= f then
      done[f] = true
      L.write_file(string.format("cave_%05d.bin", L.frame), ffi.string(base, 512))
    end
  end
end)