-- QA probe: read-only window on the battle clock and the words the ffwd hook gates on.
-- No pokes and no cave-resident counters: the cave's padding may be game scratch,
-- and pokes prove nothing on this dynarec (2026-12-10, qa_ffwd20/22).
-- Log format: F=frame acc=battle clock padR/padL=engine pad words held=0x8009AC5C
-- (the active-high held-pad mask the hook gates on) actor=0x800F39E0.
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd(a) return hw32[math.floor((a - 0x80000000) / 4)] end
L.on_frame(function()
  if L.frame % 60 ~= 0 then return end
  L.log(string.format("F %d acc=%08X padR=%04X padL=%04X held=%08X actor=%04X",
    L.frame, rd(0x800F39E4), rd(0x800F83E0) & 0xFFFF, rd(0x800F83E4) & 0xFFFF,
    rd(0x8009AC5C), rd(0x800F39E0) & 0xFFFF))
end)
