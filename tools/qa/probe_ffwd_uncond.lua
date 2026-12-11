-- QA probe: the unconditional-pump hook (qa_ffwd_u, 2026-12-11).
-- No pokes, no pad transactions: the hook has no gate in this build, so the
-- only questions are (1) does the battle clock advance faster than retail and
-- (2) do animations still progress (shots) instead of freezing or desyncing.
-- Battle-state words match probe_limitpause.lua (menu/pause/mode/actor) so the
-- blips in acc can be told apart from real battle episodes.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local MENU, PAUSE, MODE, ACTOR, ACC = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x800F39E0, 0x800F39E4
L.on_frame(function()
  local f = L.frame
  if f >= 17000 and f <= 26000 and f % 30 == 0 then
    L.log(string.format("F %d acc=%08X menu=%04X pause=%08X mode=%04X actor=%04X",
      f, r32(ACC), r16(MENU), r32(PAUSE), r16(MODE), r16(ACTOR)))
  end
  if f >= 18000 and f <= 25200 and f % 240 == 0 then
    L.shot(string.format("ffwd_u_%05d.png", f))
  end
end)