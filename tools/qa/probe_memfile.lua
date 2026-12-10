-- probe_memfile.lua: dump main RAM via PCSX.getMemoryAsFile (dump_ram proved stale).
L.on_frame(L.safe(function(n)
  if n == 400 then
    local ok, err = pcall(function() PCSX.getMemoryAsFile("ram_file") end)
    L.log("MEMFILE ok=" .. tostring(ok) .. " " .. tostring(err))
    local ok2 = pcall(require, "ffi")
    L.log("FFI " .. tostring(ok2))
  end
  if n == 430 then L.finish(0) end
end))
