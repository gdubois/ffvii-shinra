-- site dump at f2500: locate the retail gate prologue pair in this session's RAM
local mem = PCSX.getMemPtr()
local function rd(a) return ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] end
L.on_frame(function(f)
  if f ~= 2500 then return end
  local hits = 0
  for a = 0x800A0000, 0x800CFFFF, 4 do
    if rd(a) == 0x27BDFFC8 and rd(a + 4) == 0xAFB00010 then
      L.log(string.format("GATEPAIR %08x next=%08x", a, rd(a + 8))); hits = hits + 1
      if hits > 15 then break end
    end
  end
  L.log(string.format("word@800A1158=%08x @+4=%08x @+8=%08x", rd(0x800A1158), rd(0x800A115C), rd(0x800A1160)))
  local hits2 = 0
  for a = 0x80000000, 0x801FFFFF, 4 do
    if rd(a) == 0x27BDFFC8 and rd(a + 4) == 0xAFB00010 and rd(a + 8) == 0x00008013 then
      L.log(string.format("EXACTPAIR %08x", a)); hits2 = hits2 + 1
      if hits2 > 10 then break end
    end
  end
end)
