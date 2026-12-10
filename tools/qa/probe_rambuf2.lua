-- probe_rambuf2.lua: one RAM dump per run at frame 400 (TAG via --var), so an offline
-- cross-run diff isolates FF7's pad word (l1 clears bit10, r1 bit11, active low).
L.on_frame(L.safe(function(n)
  if n == 400 then L.dump_ram("ram_" .. (TAG or "x")) end
  if n == 430 then L.finish(0) end
end))
