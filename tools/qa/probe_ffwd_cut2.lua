-- probe_ffwd_cut2.lua -- the decisive cutscene-driver trace (docs/ffwd-re-findings.md open
-- question 3). qa_ffwd_cutwriter watched three cluster words but disp965C (0x8009665C) is the
-- per-frame GPU word that choked the interpreter at ~f840, and it ran on d3_junon whose
-- field->battle walk hard-freezes the interpreter at ~f2200 - never reaching the ~f3568 episode.
-- This probe watches ONLY the two cutscene-specific words - the 0x800782F4 array base (reset at
-- episode start) and 0x800783C0 - which are quiet outside an episode, so every write is
-- episode-related and the writing PC can be aggregated with no fixed window. It runs on
-- d3_battle (mid-battle, no walk): qa_skip/run4 reached f26482 there with no freeze. Gauge
-- pokes + mode=2 keep a limit available; the route's circles confirm it. MENU/PAUSE transitions
-- are logged to confirm the limit fired; a final screenshot shows the screen. Needs emu.py
-- --debugger. Vars: STOP (end frame).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local STOP = tonumber(STOP or 6000)

-- The two cutscene-specific words (one per non-fatal cluster). NOT 0x8009665C: per-frame GPU.
local C = {
  { name = "disp2F4", addr = 0x800782F4 },
  { name = "disp3C0", addr = 0x800783C0 },
}
local lastmenu, lastpause = nil, nil
for _, c in ipairs(C) do
  c.hits, c.minf, c.maxf, c.seen = 0, nil, nil, {}
  L.on_write(c.addr, c.addr + 3, L.safe(function(addr, a2, a3)
    c.hits = c.hits + 1
    local n, pc = L.frame, L.pc()
    if not c.minf or n < c.minf then c.minf = n end
    if not c.maxf or n > c.maxf then c.maxf = n end
    c.seen[pc] = (c.seen[pc] or 0) + 1
    if c.hits <= 6 then
      L.log(string.format("H %s addr=%s frame=%d pc=%08X args=%s,%s",
        c.name, tostring(addr), n, pc, tostring(a2), tostring(a3)))
    end
  end))
end

L.log("CUT2 start state=d3_battle stop=" .. STOP)
L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  -- keep gauges full only across the menu-navigation window, then let the episode play clean
  if n >= 200 and n < 2400 and n % 60 == 0 then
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
  if n == STOP then
    L.shot("final")
    for _, c in ipairs(C) do
      local line = ""
      for pc, cnt in pairs(c.seen) do line = line .. string.format("%08X:%d ", pc, cnt) end
      L.log(string.format("SUMMARY %s hits=%d span=%s-%s writers{%s}",
        c.name, c.hits, tostring(c.minf), tostring(c.maxf), line))
    end
    if C[1].hits == 0 and C[2].hits == 0 then
      L.log("NO CUTSCENE WRITES: the limit episode never played (menu sequence wrong?)")
    end
    L.finish(0)
  end
end))
