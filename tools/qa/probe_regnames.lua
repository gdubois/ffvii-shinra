-- probe_regnames.lua: discover the psxRegisters GPR field names (boot only).
-- Tries candidate member names on PCSX.getRegisters() and logs which resolve.
local done = false
L.on_frame(function()
  if done then return end
  if L.frame == 10 then
    done = true
    local r = PCSX.getRegisters()
    for _, k in ipairs({"pc", "GPR", "CP0"}) do
      local ok, v = pcall(function() return r[k] end)
      L.log(string.format("reg.%s %s", k, ok and "ok" or "FAIL"))
    end
    for _, k in ipairs({"at", "v0", "sp", "ra", "gp", "lo", "hi"}) do
      local ok, v = pcall(function() return r.GPR.n[k] end)
      L.log(string.format("reg.GPR.n.%s %s %s", k, ok and "ok" or "FAIL", ok and string.format("%08x", v) or ""))
    end
    local ok, v = pcall(function() return r.GPR.r[29] end)
    L.log(string.format("reg.GPR.r[29] %s %s", ok and "ok" or "FAIL", ok and string.format("%08x", v) or ""))
  end
end)