-- probe_ep_hb.lua -- heartbeat for restored-state episode runs: proves the run is
-- progressing (vs silently stuck) and tracks the cutscene state machine.
--   emu.py ... --script probes/probe_ep_hb.lua [--var HB_STEP=100]
-- Words: episode state 0x80095DD4, menu 0x800F3896, submenu 0x800F3894 (BATTLE.X
-- confirm handler 0x800E0120 reads/writes both menu words).
local ffi = require("ffi")
local mem = ffi.cast("uint16_t*", PCSX.getMemPtr())
local function rd16(a) return mem[math.floor((a - 0x80000000) / 2)] end
local STEP = HB_STEP or 100
local last = -1e9
L.on_frame(function(f)
  if f - last < STEP then return end
  last = f
  L.log(string.format("HB f%d state=%04X menu=%04X sub=%04X",
    f, rd16(0x80095DD4), rd16(0x800F3896), rd16(0x800F3894)))
end)