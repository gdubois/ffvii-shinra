-- probe_bus.lua: find a Lua-side bus read (for the pad register) and log pad-candidate
-- words idle vs held. Presses: route holds l1/r1 after frame 600.
local function tryread(fn, addr)
  local ok, v = pcall(fn, addr)
  return ok and v or nil
end
L.on_frame(L.safe(function(n)
  if n == 60 then
    local names = {}
    for k in pairs(PCSX) do names[#names + 1] = k end
    table.sort(names)
    L.log("API " .. table.concat(names, ","))
    for _, a in ipairs({0x1F801040, 0x1F801044, 0x1F801050, 0x1F801070, 0x1F801074, 0x1F800000}) do
      for _, cand in ipairs({
          function(x) return PCSX.read16(x) end,
          function(x) return PCSX.read8(x) end,
        }) do
        local v = tryread(cand, a)
        if v ~= nil then L.log(string.format("RDOK %08x %04x", a, v)) break end
      end
    end
  end
  if n == 620 then L.log(string.format("V %04x %04x %04x",
    tryread(function(x) return PCSX.read16(x) end, 0x1F801074) or 0,
    tryread(function(x) return PCSX.read16(x) end, 0x1F801050) or 0,
    tryread(function(x) return PCSX.read16(x) end, 0x1F801040) or 0)) end
  if n == 700 then L.log(string.format("V %04x %04x %04x",
    tryread(function(x) return PCSX.read16(x) end, 0x1F801074) or 0,
    tryread(function(x) return PCSX.read16(x) end, 0x1F801050) or 0,
    tryread(function(x) return PCSX.read16(x) end, 0x1F801040) or 0)) end
  if n == 900 then L.finish(0) end
end))
