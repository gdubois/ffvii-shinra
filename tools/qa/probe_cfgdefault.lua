-- probe_cfgdefault.lua: clean-boot trace of the ATB mode words.
-- CONFIG 0x8009D7BE bits 6-7 carry the mode; the new-game default writer is EXE
-- 0x80026258 (`ori $v0, $zero, imm`) storing with `sh $v0, -0x2842($at)` at
-- 0x800262B4 - tools/cfgwait.py patches the immediate to 0x81 = Wait. BATTLE
-- 0x800F7DAA is the mode word battle init derives from the config. Answers the
-- 2026-12-15 playtest issue 1: does a clean boot initialize Wait?
local CONFIG, BATTLE = 0x8009D7BE, 0x800F7DAA
local function rd(a)
  return ffi.cast("uint16_t*", PCSX.getMemPtr() + (a - 0x80000000))[0]
end
L.on_frame(function(f)
  if f % 200 == 0 and f <= 20000 then
    L.log(string.format("f%d config=%04x battle=%04x", f, rd(CONFIG), rd(BATTLE)))
  end
end)