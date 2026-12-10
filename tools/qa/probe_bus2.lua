-- probe_bus2.lua: inspect PCSX.getReadLUT / getScratchPtr / SIO0 pad object for a
-- bus-side pad word. Route holds l1 600-629.
L.on_frame(L.safe(function(n)
  if n == 60 then
    local ok, lut = pcall(function() return PCSX.getReadLUT() end)
    L.log(string.format("LUT type=%s ok=%s", type(lut), tostring(ok)))
    if ok and lut ~= nil then
      if type(lut) == "function" then
        for _, a in ipairs({0x1F801040, 0x1F801074}) do
          local o, v = pcall(lut, a)
          L.log(string.format("LUTFN %08x ok=%s v=%s", a, tostring(o), tostring(v)))
        end
      elseif type(lut) == "table" then
        local c = 0
        for k, v in pairs(lut) do c = c + 1 if c < 6 then L.log(string.format("LUTT %s %s", tostring(k), tostring(v))) end end
        L.log("LUT count " .. c)
        for _, a in ipairs({0x1F801040, 0x1F801074}) do
          local v = lut[a]
          L.log(string.format("LUTTIDX %08x v=%s", a, tostring(v)))
        end
      end
    end
    local pad = PCSX.SIO0.slots[1].pads[1]
    local names = {}
    for k in pairs(pad) do names[#names + 1] = k .. "=" .. tostring(pad[k]) end
    table.sort(names)
    L.log("PAD " .. table.concat(names, ","))
  end
  if n == 620 or n == 700 then
    local pad = PCSX.SIO0.slots[1].pads[1]
    local names = {}
    for k in pairs(pad) do names[#names + 1] = k .. "=" .. tostring(pad[k]) end
    table.sort(names)
    L.log(string.format("PAD%d ", n) .. table.concat(names, ","))
  end
  if n == 900 then L.finish(0) end
end))
