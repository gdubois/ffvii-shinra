-- probe_padevent.lua: log every guest write to the pad words during a battle chord
-- press, to learn the dispatch's write semantics (held mask vs edge bits) and whether
-- battle ever touches the field held-word 0x8009AC5C.
L.on_write(0x800F83E0, 0x800F83F0, L.safe(function(...)
  L.log("WR83 " .. table.concat({...}, " "))
end))
L.on_write(0x8009AC5C, 0x8009AC74, L.safe(function(...)
  L.log("WR5C " .. table.concat({...}, " "))
end))
L.on_frame(L.safe(function(n)
  if n == 20360 then L.log("MARK chord-press") end
  if n == 20960 then L.log("MARK chord-release") end
  if n == 21600 then L.finish(0) end
end))
