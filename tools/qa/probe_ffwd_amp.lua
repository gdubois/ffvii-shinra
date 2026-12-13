-- probe_ffwd_amp.lua: on-demand fast-forward QA for the ffwd hook (open item #2 revival).
-- Trigger recipe identical to probe_ffwd_clock/pump (gauge pokes to 0xFF, MODE=2 Wait,
-- four circles 150 apart; the fourth confirms the limit ~f3568). The route holds L1+R1
-- across the episode window (HELD/PARTIAL arms) or not at all (CONTROL); the hook cave
-- (EXE 0x8004B97C) reads the chord over an SIO0 bit-bang each dispatcher entry and runs
-- the cutscene dispatcher body (0x8003D828) up to 4x per entry while held.
-- The d3_junon state's RAM carries the pre-hook EXE, so at frame 0 the probe injects the
-- hook itself: the same jump word + 500-byte cave bytes tools/ffwd_amp.py patches into the
-- disc image. Injection is self-verifying - the retail entry word (0x3C028005), the delay
-- slot (0x8C421568) and the zero cave padding must all match before anything is written;
-- a drifted site aborts the run. If the jump word is already in place (cold boot of the
-- patched image), injection is skipped.
-- What this run answers:
--   1. Acceleration: EPEND (episode end = MENU->0000 after the confirm) comes earlier in
--      HELD than in CONTROL, and the beat clock 0x80051568 advances ~4x per frame held.
--   2. On-demand: the PARTIAL arm releases 150 frames in; its EPEND lands between HELD
--      and CONTROL (accelerated head, native tail).
--   3. Coexistence: D_TO (cave pad-timeout counter) stays 0 - the cave's SIO0 transaction
--      does not corrupt the game's own pad sampling - and the tail start/cross still
--      register (MENU transitions logged after release).
-- Cave debug counters (tools/ffwd_amp.py DATA = CAVE+508): D_ENT/D_AMP/D_TO at 0x8004BB78/7C/80.
-- Per 120-frame window while held: D_ENT ~+120 (one entry/frame), D_AMP ~+360 (three
-- amplified reruns), clock ~+480 (four body runs); CONTROL: D_AMP +0.
-- Vars: CONFIRM, END_AT.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) return mem32[idx(a)] end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CLOCK = 0x80051568            -- cutscene beat clock; the dispatcher body bumps it
local D_ENT, D_AMP, D_TO = 0x8004BB78, 0x8004BB7C, 0x8004BB80

-- hook injection (mirror of tools/ffwd_amp.py patch_exe)
local HOOK, DELAY, CAVE_ADDR = 0x8003D828, 0x8003D82C, 0x8004B97C
local HOOK_WORD = 0x08012E5F        -- j 0x8004B97C
local HOOK_RETAIL, DELAY_RETAIL = 0x3C028005, 0x8C421568
local CAVE_HEX = "d8ffbd270000a8af0400a9af0800a2af0c00a3af1000b8af1400b9af1800aaaf2000bfaf801f0a3c4a10588d1c00b8af030019344a1059ad0580013c78bb288c0100082578bb28ac01001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e0108000000004010489142001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e0108000000004010489100001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e010800000000401048912148080000001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e010800000000401048910042080025482801000c29311a002015000000007cbb288c010008257cbb28ac040018340580023c6815428c0cf6000c00000000ffff1827faff0017000000001c00b98f801f0a3c4a1059ad0000a88f0400a98f0800a28f0c00a38f1000b88f1400b98f1800aa8f2000bf8f2800bd270800e003000000001c00b98f801f0a3c4a1059ad0000a88f0400a98f0800a28f0c00a38f1000b88f1400b98f1800aa8f2000bf8f2800bd270580023c6815428c0cf6000800000000"

local CONFIRM = tonumber(CONFIRM or 3568)
local END_AT = tonumber(END_AT or 6300)

local lastmenu, lastpause = nil, nil
local ep_end = nil
local ep_started = false
local injected = false

L.on_frame(L.safe(function(n)
  -- injection: the state's RAM is not restored at the first callbacks (the hook site
  -- reads zeros until the restore lands, ~n<60), so retry until the site is readable;
  -- then verify the retail entry + delay slot and the zero cave padding, and inject.
  if not injected and n <= 300 then
    local w, d = r32(HOOK), r32(DELAY)
    if w == HOOK_WORD then
      L.log(string.format("HOOK present in state (%08x) at n=%d", w, n))
      injected = true
    elseif w == HOOK_RETAIL and d == DELAY_RETAIL then
      for i = 0, #CAVE_HEX / 2 - 1 do
        if mem[off(CAVE_ADDR) + i] ~= 0 then
          L.log("CAVE region not zero - state EXE differs; aborting")
          L.finish(1)
          return
        end
      end
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE_ADDR) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK)] = HOOK_WORD
      L.log(string.format("HOOK injected: %08x -> cave %08x (%d bytes) at n=%d", HOOK, CAVE_ADDR, #CAVE_HEX / 2, n))
      injected = true
    end
  end

  -- battle-mode re-assert + limit-gauge top-up: the proven trigger recipe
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

  -- episode-boundary timeline
  local m, p = r16(MENU), r16(PAUSE)
  if n > CONFIRM and m ~= 0 then ep_started = true end
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  lastmenu, lastpause = m, p

  -- episode end: first MENU->0000 after the episode has opened (the confirm transient
  -- before the cutscene also reads MENU=0000 - qa_ffwd_amp run 1 false-positived on it)
  if ep_end == nil and ep_started and m == 0x0000 then
    ep_end = n
    L.log(string.format("EPEND %d", n))
    L.shot("epend")
  end

  -- progression line through the episode window
  if n >= CONFIRM - 240 and n % 120 == 0 and n <= END_AT then
    L.log(string.format("S %d menu=%04x pause=%04x clock=%d ent=%d amp=%d to=%d",
      n, m, p, r32(CLOCK), r32(D_ENT), r32(D_AMP), r32(D_TO)))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.log(string.format("FINAL ent=%d amp=%d to=%d clock=%d",
      r32(D_ENT), r32(D_AMP), r32(D_TO), r32(CLOCK)))
    L.shot("end")
    L.finish(0)
  end
end))