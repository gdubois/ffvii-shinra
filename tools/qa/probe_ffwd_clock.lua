-- probe_ffwd_clock.lua: measurement run for the ffwd skip hook (open item #2).
-- Same recipe as qa_limitrun3/5 (gauge pokes, mode=2 Wait, four circles; the fourth
-- confirms the limit ~f3562), minus the Start press, plus a wide RAM diff: every
-- DIFF_EVERY frames every 32-bit word of 0x80060000-0x801C0000 is compared against
-- the previous sample and every change is logged. Run 2-3 diffed only the menu/Start
-- states; run 4 only hooked specific words - the animation clock was never diffed
-- during an episode. Offline analysis (monotonic counters, periodic words, boundary
-- transitions) names the clock; a second --debugger run then hooks its writer.
-- Vars: CONFIRM (fourth-circle frame), SHOTLO/SHOTHI (screenshot span).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local DIFFLO, DIFFHI, DIFF_EVERY = 3000, 6600, 8
local LO_A, HI_A = 0x80060000, 0x801C0000
local LO_W, HI_W = 98304, 458752   -- (LO_A-HI_A - 0x80000000) / 4
local N = HI_W - LO_W              -- 360448 words = 1.4 MB

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CLUSTER_W = 250924           -- off(0x800F50B0) / 4; five words B0..C0
local CONFIRM = tonumber(CONFIRM or 3568)
local SHOTLO = tonumber(SHOTLO or 3300)
local SHOTHI = tonumber(SHOTHI or 6300)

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
    elseif n % DIFF_EVERY == 0 then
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
  if n == CONFIRM + 400 then
    for i = 0, 2 do
      if r8(GAUGE[i + 1]) == 0x00 then consumed = true end
    end
    L.log(string.format("CONSUMED %s at %d", tostring(consumed), n))
  end
  if n >= CONFIRM and n % 300 == 0 then
    local t = {}
    for i = 0, 2 do
      t[#t + 1] = string.format("%02x/%02x", r8(GAUGE[i + 1]), r8(PARTY + i * STRIDE + 0x0F))
    end
    L.log(string.format("G %d %s", n, table.concat(t, " ")))
  end
  if SHOTLO > 0 and n >= SHOTLO and n <= SHOTHI and n % 60 == 0 then
    L.shot(string.format("anim_f%d.png", n))
  end
  if n == DIFFHI then
    L.log(string.format("END consumed=%s", tostring(consumed)))
    L.finish(0)
  end
end))