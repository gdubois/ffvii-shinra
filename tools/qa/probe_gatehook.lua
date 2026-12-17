-- probe_gatehook.lua: episode-window measurement + cave-span residency poll for the
-- gate-site ffwd hook (tools/ffwd_skip.py edit 7 v2, BATTLE.X 0x800A1158 -> cave
-- 0x800F1E78). The episode is detected by the beat-machine state word (0x80095DD4 == 2),
-- not by menu words: in state-in arms the episode can start before the recipe circles.
-- CHORD=1 makes the probe itself hold l2+r2 for 2400 frames from episode detection, so
-- both arms share one route and the hold covers the episode regardless of its start.
-- EPEND = first frame the state word leaves 2 after an episode was seen; a clk stall
-- inside the episode (clk word frozen while state == 2) is the hook-hang signature and
-- is visible in the dense C lines. GV polls the claimed cave span every 10 frames: the
-- boot pair is the hook's code bytes (disc code wins over state-in for the code region,
-- session 6), so any later pair change is a game write into the span.
-- Vars: CHORD, EP_LO, EP_HI, END_AT.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CLK, STATE = 0x80051568, 0x80095DD4
-- dispatch-arm condition, the cave's chord input, and the patched site word
local EMODE, PAD, SITE = 0x8009C560, 0x80062D78, 0x800A1158
local CAVE_LO, CAVE_LEN = 0x800F1E78, 104  -- the span ffwd_skip claims (guest address)

local CHORD = tonumber(CHORD or 0)
local EP_LO = tonumber(EP_LO or 2400)
local EP_HI = tonumber(EP_HI or 4000)
local END_AT = tonumber(END_AT or 6500)

local lastmenu, lastpause = nil, nil
local ep, ep_end = 0, nil
local chorded = false
local dumped = false
local dumped_mid = false
local dumped_post = false
local dumped_early = false
local dumped_late = false
local DUMP_PREFIX = DUMP_PREFIX or "D:/ai_workbench/translate/ffvii-shinra/work/qa_reldump/"

L.on_frame(L.safe(function(n)
  -- battle-mode re-assert + limit-gauge top-up: the proven trigger recipe
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and ep == 0 and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end

  local st = r16(STATE)
  if ep == 0 and st == 2 and n > 1200 then
    ep = n
    L.log(string.format("EP %d", n))
    if CHORD == 1 and not chorded then
      chorded = true
      L.press("l2+r2", 2400)
    end
  elseif ep > 0 and ep_end == nil and st ~= 2 then
    ep_end = n
    L.log(string.format("EPEND %d", n))
  end

  -- one-shot RAM snapshots (pre, pre-end, mid, post episode): runtime liveness of
  -- candidate cave spans; DUMP_PREFIX keeps reruns from reading each other's files
  if not dumped_late and n >= 4000 then
 dumped_late = true
 L.dump_ram(string.format("%sram_f%d.bin", DUMP_PREFIX, n))
 end
 if not dumped_early and n >= 2400 then
    dumped_early = true
    L.dump_ram(string.format("%sram_f%d.bin", DUMP_PREFIX, n))
  end
  if not dumped and ep == 0 and n >= 2000 then
    dumped = true
    L.dump_ram(string.format("%sram_f%d.bin", DUMP_PREFIX, n))
  end
  if ep > 0 and not dumped_mid and n >= 3000 then
    dumped_mid = true
    L.dump_ram(string.format("%sram_f%d.bin", DUMP_PREFIX, n))
  end
  if ep_end ~= nil and not dumped_post and n >= 5000 then
    dumped_post = true
    L.dump_ram(string.format("%sram_f%d.bin", DUMP_PREFIX, n))
  end

  local m, p = r16(MENU), r16(PAUSE)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  lastmenu, lastpause = m, p

  -- clock + sub-phase trajectory: dense inside the window, sparse outside it.
  -- emode = episode-mode halfword (the EXE dispatch arm that calls the gate);
  -- pad = decoded button halfword (the cave's chord-check input);
  -- site = the gate prologue word (j cave once the hooked module is loaded).
  if (n >= EP_LO - 240 and n <= EP_HI + 240 and n % 8 == 0) or n % 60 == 0 then
    L.log(string.format(
      "C %d clk=%08x state=%04x emode=%04x pad=%04x site=%08x menu=%04x pause=%04x",
      n, r32(CLK), st, r16(EMODE), r16(PAD), r32(SITE), m, p))
  end

  -- cave-span residency: boot pair = the hook's code bytes; a change is a game write
  if n >= 100 and n % 10 == 0 then
    local base = off(CAVE_LO)
    local sum, nz = 0, 0
    for i = 0, CAVE_LEN - 1 do
      local v = mem[base + i]
      if v ~= 0 then nz = nz + 1 end
      sum = (sum + v) % 4294967296
    end
    L.log(string.format("GV %d %d %d %08x", n, sum, nz, r32(CAVE_LO)))
    -- diagnostic-build data words: gate-entry counter + state/emode snapshots
    L.log(string.format(
      "CX %d cnt=%d stw=%04x emw=%04x",
      n, r32(CAVE_LO + 116), r16(CAVE_LO + 120), r16(CAVE_LO + 124)))
  end

  -- episode screenshots: across the window + resume
  if n >= 2440 and n <= 4060 and n % 60 == 0 then
    L.shot(string.format("ep_f%d.png", n))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.finish(0)
  end
end))