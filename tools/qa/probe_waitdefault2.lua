-- probe_waitdefault2.lua: per-frame word trace for the wait-by-default gates (v1.6.1).
-- Unlike probe_waitdefault.lua this logs every frame (no chunk hashing) and also the
-- battle-state byte 0x80163C7C (f(0x800A4A80) pauses on 4/5) and the config halfword
-- 0x8009D7BE (bits 6-7 feed the mode word via BATINI). Set FORCE=1 (--var FORCE=1) to
-- write mode 0 every frame from n>=6000, proving the flipped gates fire for an unset
-- mode word against whatever normalises it to Recommended mid-battle.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local h = ffi.cast("uint16_t*", mem)
local b = mem
L.on_frame(L.safe(function(n)
  if n < 6000 or n > 26000 then return end
  if FORCE == 1 then h[0xF7DAA / 2] = 0 end
  local mb = h[0xF3896 / 2]      -- menu word, guest 0x800F3896
  local mode = h[0xF7DAA / 2]    -- ATB mode, guest 0x800F7DAA
  local pause = h[0xF7DE8 / 2]   -- gate hold flag, guest 0x800F7DE8 (bit0: 1 = clock frozen)
  local st = b[0x163C7C]         -- battle state byte, guest 0x80163C7C
  local cfg = h[0x9D7BE / 2]     -- config halfword, guest 0x8009D7BE (bits 6-7 = ATB mode)
  L.log(string.format("F%d menu=%04x mode=%04x pause=%04x st=%02x cfg=%04x",
      n, mb, mode, pause, st, cfg))
end))