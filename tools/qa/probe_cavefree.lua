-- QA probe: runtime-write monitor for the ffwd-amp hook cave candidates.
-- The 2026-12-17 DuckStation freeze (work/hooktest2/black screen.sav) proved the
-- old cave region 0x8004B97C is live: the game overwrote cave words 3 and 6
-- during the New Game intro, so the hook jumped into game data. This probe
-- polls byte sums + nonzero counts of every zero-run candidate every 10 frames
-- across scenes; a region whose pair stays at its boot value (0 0 cold) is
-- write-free in the scenes covered. State/clock words ride along for scene
-- context in the offline parse.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local REGIONS = {
  {"A", 0x8004A6EC, 1032},  -- zero run before the old cave
  {"B", 0x8004B97C, 668},   -- the old (clobbered) cave run - control
  {"C", 0x800504A4, 4208},  -- zero run in the data segment
  {"D", 0x8005238B, 260},   -- unaligned run after a data region
  {"E", 0x80062390, 128},   -- the only run zero in the DuckStation freeze state
  {"F", 0x80062C00, 128},   -- run near the pad word
}
local function be32(addr)
  local o = addr - 0x80000000
  return mem[o] * 16777216 + mem[o + 1] * 65536 + mem[o + 2] * 256 + mem[o + 3]
end
L.on_frame(function()
  if L.frame < 100 or L.frame % 10 ~= 0 then return end
  local parts = { string.format("CF f=%d st=%08x clk=%08x",
    L.frame, be32(0x80095DD4), be32(0x80051568)) }
  for _, r in ipairs(REGIONS) do
    local base = r[2] - 0x80000000
    local sum, nz = 0, 0
    for i = 0, r[3] - 1 do
      local v = mem[base + i]
      if v ~= 0 then nz = nz + 1 end
      sum = (sum + v) % 4294967296
    end
    parts[#parts + 1] = string.format("%s %d %d", r[1], sum, nz)
  end
  L.log(table.concat(parts, " "))
end)
