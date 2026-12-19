-- probe_dump.lua: dump main RAM at three frames around a menu tap so an offline
-- diff can name the words the command menu moves.
L.on_frame(L.safe(function(n)
  if n == 95 then L.dump_ram("ram95.bin")
  elseif n == 105 then L.dump_ram("ram105.bin")
  elseif n == 145 then L.dump_ram("ram145.bin") end
end))
