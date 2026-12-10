-- probe_ffidump.lua: dump main RAM through FFI + getMemPtr (dump_ram and
-- getMemoryAsFile both proved useless). Route holds a button 380-440.
local ffi = require("ffi")
L.on_frame(L.safe(function(n)
  if n == 400 then
    local ok, err = pcall(function()
      local mp = PCSX.getMemPtr()
      local f = io.open("/mnt/d/ai_workbench/translate/ffvii-shinra/work/ram_ffidump.bin", "wb")
      if not f then error("io.open failed") end
      f:write(ffi.string(mp, 2097152))
      f:close()
    end)
    L.log("FFIDUMP ok=" .. tostring(ok) .. " " .. tostring(err))
  end
  if n == 430 then L.finish(0) end
end))
