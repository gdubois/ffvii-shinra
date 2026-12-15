-- probe_beat_recon.lua: cold-boot recon - is a beat-machine episode (STATE != 0)
-- reachable on the current build, and does the edit-7 hook fire per frame there?
L.on_frame(function(f)
  if f % 50 ~= 0 then return end
  local rd = function(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end
  L.log(string.format("f%d state=%04x clk=%08x ent=%d gate=%d to=%d",
    f, rd(0x80095DD4) & 0xFFFF, rd(0x80051568), rd(0x8004BB78), rd(0x8004BB7C), rd(0x8004BB80)))
end)
