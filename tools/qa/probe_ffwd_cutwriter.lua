-- probe_ffwd_cutwriter.lua -- names the writers of the cutscene's live display words, the
-- one remaining path in docs/ffwd-re-findings.md (open question 3): the limit episode rides a
-- per-frame display-rebuild path (a 9-word sprite-record array at 0x800782F4-0x80078388, reset
-- at episode start, inactive by ~f4862) whose progression driver was never located. The wide
-- RAM diff (qa_ffwd_clock) put the episode's active words in three clusters - the 0x800782F4
-- array, 0x800783B8-E4 / 0x800788D0-B50, and 0x8009665C-C8C - all rewritten every diff. This
-- probe watches one word per cluster, aggregates the writing PC over the episode window, and
-- logs the frame span, so the rebuild/update function can be disassembled and its frame/timer
-- state read. The four global counters are NOT watched: the findings proved they run
-- continuously through the episode (they are not the per-episode clock). Same recipe as
-- qa_ffwd_clock (gauge pokes, mode=2 Wait, four circles; the fourth confirms ~f3568).
-- Needs emu.py --debugger (interpreter). Vars: STOP (end frame), CONFIRM (fourth-circle frame).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CONFIRM = tonumber(CONFIRM or 3568)
local STOP = tonumber(STOP or 5000)
local EPLO, EPHI = 3400, 4900   -- episode window for PC aggregation (reset ~3568, inactive ~4862)

-- One word per active cluster: the findings' array base, the most-active 0x80078 word,
-- and the 0x80096 cluster.
local C = {
  { name = "disp2F4", addr = 0x800782F4 },
  { name = "disp3C0", addr = 0x800783C0 },
  { name = "disp965C", addr = 0x8009665C },
}
local lastmenu, lastpause = nil, nil
for _, c in ipairs(C) do
  c.hits, c.ep_hits, c.minf, c.maxf, c.seen = 0, 0, nil, nil, {}
  L.on_write(c.addr, c.addr + 3, L.safe(function(addr, a2, a3)
    c.hits = c.hits + 1
    local n, pc = L.frame, L.pc()
    if not c.minf or n < c.minf then c.minf = n end
    if not c.maxf or n > c.maxf then c.maxf = n end
    if n >= EPLO and n <= EPHI then
      c.ep_hits = c.ep_hits + 1
      c.seen[pc] = (c.seen[pc] or 0) + 1
      if c.ep_hits <= 3 then
        L.log(string.format("H %s addr=%s frame=%d pc=%08X args=%s,%s",
          c.name, tostring(addr), n, pc, tostring(a2), tostring(a3)))
      end
    end
  end))
end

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
  if n == STOP then
    for _, c in ipairs(C) do
      local line = ""
      for pc, cnt in pairs(c.seen) do line = line .. string.format("%08X:%d ", pc, cnt) end
      L.log(string.format("SUMMARY %s hits=%d ephits=%d span=%s-%s writers{%s}",
        c.name, c.hits, c.ep_hits, tostring(c.minf), tostring(c.maxf), line))
    end
    L.finish(0)
  end
end))