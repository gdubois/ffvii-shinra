-- probe_clkamp_writer.lua: hardware write-watch on the cutscene clock word
-- 0x80051568. The shipped hook site (exe 0x8003D854) never executes, so the
-- +1/frame writer is elsewhere; this catches its PC. Needs --debugger.
-- Logs every write PC in frames [WLO, WHI), plus a distinct-PC census at the end.
-- window overridable per run via --var FFWD_WLO=<n> --var FFWD_WH=<n>
-- (mid-episode restore runs need a window starting at 0: the frame counter
-- restarts at the restore, and the cold recipe cannot reach 3600 under
-- --debugger anyway - the ~f2200 Junon interpreter freeze is in the way)
local WLO, WHI = tonumber(_G.FFWD_WLO) or 3600, tonumber(_G.FFWD_WH) or 4200
local census = {}
local total = 0

L.on_write(0x80051568, 0x8005156B, L.safe(function(addr, width, cause)
  total = total + 1
  local pc = L.pc()
  if L.frame >= WLO and L.frame < WHI then
    L.log(string.format("W %d pc=%08x width=%d", L.frame, pc, width or 0))
  end
  census[pc] = (census[pc] or 0) + 1
end))

L.on_frame(L.safe(function(n)
  if n == WHI then
    local pcs = {}
    for pc in pairs(census) do pcs[#pcs + 1] = pc end
    table.sort(pcs, function(a, b) return census[a] > census[b] end)
    for i = 1, math.min(#pcs, 12) do
      L.log(string.format("WCENSUS pc=%08x n=%d", pcs[i], census[pcs[i]]))
    end
    L.log(string.format("WCENSUS total=%d frames=%d", total, n))
  end
end))