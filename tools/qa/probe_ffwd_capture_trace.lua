-- probe_ffwd_capture_trace.lua: cutscene-writer trace on a captured intermediate state.
-- Restores the state saved by probe_ffwd_capture.lua at ~f3600 (cutscene just triggered,
-- absolute frames) under emu.py --debugger. The battle's Junon-specific f2200 freeze is
-- skipped - the capture is past it - so the cutscene code runs and its display writers are
-- caught. Watches one word per active cluster (same three as probe_ffwd_cutwriter.lua: the
-- 0x800782F4 display array, the 0x800783C0 word, the 0x8009665C word), aggregates the writing
-- PCs over the run, and heartbeats every 20 frames to prove progress (a frozen run stops
-- hearting). No route/input: the cutscene plays on its own once the limit is confirmed.
-- Frame numbers here are relative to the restore (0 = the captured frame).
-- Vars: STOP (end frame).
local STOP = tonumber(STOP or 200)
local C = {
  { name = "disp2F4", addr = 0x800782F4 },
  { name = "disp3C0", addr = 0x800783C0 },
  { name = "disp965C", addr = 0x8009665C },
}
for _, c in ipairs(C) do
  c.hits, c.minf, c.maxf, c.seen = 0, nil, nil, {}
  L.on_write(c.addr, c.addr + 3, L.safe(function(addr, a2, a3)
    c.hits = c.hits + 1
    local n, pc = L.frame, L.pc()
    if not c.minf or n < c.minf then c.minf = n end
    if not c.maxf or n > c.maxf then c.maxf = n end
    c.seen[pc] = (c.seen[pc] or 0) + 1
    if c.hits <= 3 then
      L.log(string.format("H %s addr=%s frame=%d pc=%08X args=%s,%s",
        c.name, tostring(addr), n, pc, tostring(a2), tostring(a3)))
    end
  end))
end
L.on_frame(L.safe(function(n)
  if n % 20 == 0 then
    L.log(string.format("HB %d hits=%d/%d/%d", n, C[1].hits, C[2].hits, C[3].hits))
  end
  if n == STOP then
    for _, c in ipairs(C) do
      local line = ""
      for pc, cnt in pairs(c.seen) do line = line .. string.format("%08X:%d ", pc, cnt) end
      L.log(string.format("SUMMARY %s hits=%d span=%s-%s writers{%s}",
        c.name, c.hits, tostring(c.minf), tostring(c.maxf), line))
    end
    L.finish(0)
  end
end))