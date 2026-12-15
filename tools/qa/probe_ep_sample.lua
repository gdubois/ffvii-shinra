-- probe_ep_sample.lua -- debugger-free episode sampler: logs every change of the
-- cutscene-display / state / menu words with the frame, so the episode-end frame
-- and the words that mark it are readable post-hoc (no exec hooks => no --debugger
-- => JIT rate). Pairs with probe_ep_hb.lua for the run heartbeat.
--   emu.py ... --script tools/qa/probe_ep_sample.lua
local ffi = require("ffi")
local mem16 = ffi.cast("uint16_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd16(a) return mem16[math.floor((a - 0x80000000) / 2)] end
local function rd32(a) return mem32[math.floor((a - 0x80000000) / 4)] end
local WORDS = {
  { a = 0x800782F4, rd = rd16, n = "dispF4" },
  { a = 0x800783C0, rd = rd16, n = "disp3C0" },
  { a = 0x8009665C, rd = rd16, n = "disp965C" },
  { a = 0x80095DD4, rd = rd16, n = "state9DD4" },
  { a = 0x800F3896, rd = rd16, n = "menu" },
  { a = 0x800F3894, rd = rd16, n = "sub" },
  { a = 0x800F38A2, rd = rd16, n = "selcmd" },
  { a = 0x800F99E4, rd = rd32, n = "latch" },
}
local prev = {}
for _, wd in ipairs(WORDS) do prev[wd.n] = wd.rd(wd.a) end
local last_hb = -1e9
L.on_frame(function(f)
  if f - last_hb >= 500 then
    last_hb = f
    L.log(string.format("HB f%d", f))
  end
  for _, wd in ipairs(WORDS) do
    local v = wd.rd(wd.a)
    if v ~= prev[wd.n] then
      L.log(string.format("f%d %s %04X->%04X", f, wd.n, prev[wd.n], v))
      prev[wd.n] = v
    end
  end
end)