-- probe_rambuf.lua: dump RAM idle (f250), l1-held (f610), r1-held (f670) so an offline
-- diff finds FF7's decoded pad word (l1 clears bit10, r1 clears bit11, active low).
L.on_frame(L.safe(function(n)
  if n == 250 then L.dump_ram("ram_idle") end
  if n == 610 then L.dump_ram("ram_l1") end
  if n == 670 then L.dump_ram("ram_r1") end
  if n == 800 then L.finish(0) end
end))
