-- probe_ffwd_amp_diag8b.lua: discover the register names PCSX.getRegisters() exposes.
local ok, r = pcall(function() return PCSX.getRegisters() end)
if not ok then L.log("getRegisters failed: " .. tostring(r)) L.finish(1) return end
local names = {"pc","ra","r31","at","r1","v0","r2","v1","r3","a0","r4","a1","r5",
               "t0","r8","s0","r16","sp","r29","gp","r28","fp","r30","zero","r0",
               "hi","lo","sr","cause","badVAddr"}
for _, k in ipairs(names) do
  local ok2, v = pcall(function() return r[k] end)
  if ok2 and v ~= nil then L.log(string.format("field %s = %08x", k, v)) end
end
local ok3, e = pcall(function()
  local t = {}
  for kk, vv in pairs(r) do t[#t+1] = tostring(kk) end
  return table.concat(t, ",")
end)
L.log("pairs: " .. (ok3 and e or ("unsupported: " .. tostring(e))))
L.finish(0)
