-- probe_ffwd_frames.lua: per-frame follow-up to probe_ffwd_clock (open item #2).
-- The 8-frame diff aliased with the ~8-frame animation stepping and with the cluster's
-- 8-frame oscillation, so the cutscene's frame counter was never resolved. Same recipe
-- (d3_junon state, gauge pokes, mode=2 Wait, four circles; limit confirms ~f3568), but:
--   * every frame (DIFF_EVERY=1) the entity-struct array 0x80096600-0x80096F48
--     (9 entities, stride 0x108) is diffed against the previous frame;
--   * every frame the nine entity+0x08 bytes and E0's other ramp-candidate bytes
--     (+0x39, +0x72, +0xD8) are dumped - the 8-frame run showed these ramping ~+1/sample;
--   * shots at f3600/4200/4500 only, to verify the episode reproduced.
-- Offline: the byte that ramps 0..N once per animation step (not per frame) is the
-- cutscene frame counter; a second --debugger run then hooks its writer.
-- Vars: CONFIRM (fourth-circle frame).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local DIFFLO, DIFFHI = 3400, 4900
local LO_A, HI_A = 0x80096600, 0x80096F48
local LO_W, N = math.floor(off(LO_A) / 4), math.floor((HI_A - LO_A) / 4)   -- 594 words

local ENT, ENT_STRIDE = 0x80096600, 0x108
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CLUSTER_W = math.floor(off(0x800F50B0) / 4)     -- five words B0..C0
local CONFIRM = tonumber(CONFIRM or 3568)

local prev = ffi.new("uint32_t[?]", N)
local initialized, lastmenu, lastpause, consumed = false, nil, nil, false

L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  local m, p = r16(MENU), r16(PAUSE)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  lastmenu, lastpause = m, p
  if n >= DIFFLO and n <= DIFFHI then
    if not initialized then
      for i = 0, N - 1 do prev[i] = mem32[LO_W + i] end
      initialized = true
    else
      local changed, logged = 0, 0
      for i = 0, N - 1 do
        local v = mem32[LO_W + i]
        local o = prev[i]
        if v ~= o then
          prev[i] = v
          changed = changed + 1
          if logged < 120 then
            L.log(string.format("D %d %08x %08x %08x", n, LO_A + i * 4, o, v))
            logged = logged + 1
          end
        end
      end
      if changed > logged then
        L.log(string.format("D %d ... +%d more", n, changed - logged))
      end
      if n % 40 == 0 then
        local c = {}
        for j = 0, 4 do c[#c + 1] = string.format("%08x", mem32[CLUSTER_W + j]) end
        L.log(string.format("C %d menu=%04x pause=%04x cluster=%s", n, m, p, table.concat(c, " ")))
      end
    end
  end
  if n >= DIFFLO and n <= DIFFHI then
    local t = {}
    for e = 0, 8 do t[#t + 1] = string.format("%02x", r8(ENT + e * ENT_STRIDE + 0x08)) end
    L.log(string.format("E %d 08:%s e0:%02x/%02x/%02x", n, table.concat(t, " "),
      r8(ENT + 0x39), r8(ENT + 0x72), r8(ENT + 0xD8)))
  end
  if n == CONFIRM + 400 then
    for i = 0, 2 do
      if r8(GAUGE[i + 1]) == 0x00 then consumed = true end
    end
    L.log(string.format("CONSUMED %s at %d", tostring(consumed), n))
  end
  if n == 3600 or n == 4200 or n == 4500 then
    L.shot(string.format("anim_f%d.png", n))
  end
  if n == DIFFHI then
    L.log(string.format("END consumed=%s", tostring(consumed)))
    L.finish(0)
  end
end))