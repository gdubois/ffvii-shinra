-- traceorder: per-frame site/state/clk/pc for f0..f12 under --state-in:
-- establishes when the restore lands relative to on_frame and CPU execution.
local ffi = require("ffi")
local function rd(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end
L.on_frame(function(f)
  if f <= 12 then
    local ok, pc = pcall(function() return PCSX.getRegisters().pc end)
    L.log(string.format("f%d state=%04x site=%08x clk=%08x pc=%s",
      f, rd(0x80095DD4) & 0xFFFF, rd(0x8003D854), rd(0x80051568),
      ok and string.format("%08x", pc) or "err"))
  end
end)