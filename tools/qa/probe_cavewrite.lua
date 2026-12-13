-- QA probe: write-proof for the EXE cave candidates of the ffwd-amp hook.
-- Dumps the two candidate zero-run regions plus the cutscene clock/state words
-- at three frames (idle, walking, idle) so an offline diff against the file
-- image can prove the game never writes them - in the field (d3_junon) and in
-- battle (the qa_ffwd_ramdump dump covers that scene).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local REG_A = 0x8004B97C  -- nop padding after the jump table (668 B run)
local REG_B = 0x8005238B  -- padding after a data region (261 B run)
local LEN_A, LEN_B = 672, 265
local FRAMES = {200, 1200, 2400}
local done = {}
-- PCSX-Redux's Lua has no string.pack; build the little-endian words by hand
local function le32(v)
  local t = {}
  for i = 0, 3 do
    t[#t + 1] = string.char(math.floor(v / 256^i) % 256)
  end
  return table.concat(t)
end
-- word indexes: (0x80051568-0x80000000)/4 = 0x1455A, 0x95DD4/4 = 0x25775,
--               0x51534/4 = 0x1454D, 0x51548/4 = 0x14552
L.on_frame(function()
  for _, f in ipairs(FRAMES) do
    if not done[f] and L.frame >= f then
      done[f] = true
      local hdr = le32(w[0x1455A]) .. le32(w[0x25775]) .. le32(w[0x1454D]) .. le32(w[0x14552])
      -- (clock 0x80051568, phase 0x80095DD4, ctrl 0x80051534, cb[0] 0x80051548)
      L.write_file(string.format("cavewrite_%05d_hdr.bin", f), hdr)
      L.write_file(string.format("cavewrite_%05d_a.bin", f),
        ffi.string(mem + (REG_A - 0x80000000), LEN_A))
      L.write_file(string.format("cavewrite_%05d_b.bin", f),
        ffi.string(mem + (REG_B - 0x80000000), LEN_B))
    end
  end
end)