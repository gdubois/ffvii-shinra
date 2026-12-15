-- probe_ep_writer.lua: capture the runtime context of the episode-end state=4 writer.
-- On the first write to 0x80095DD4/5 at frame >= FROM (default 20000): log pc, the store's
-- operand window (16 instruction words ending at pc), key registers, and the value; then
-- dump 0x4000 bytes of RAM at DUMP_LO (default 0x801B0000) so the module can be identified
-- offline against the gunzipped .X copies.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local by = ffi.cast("uint8_t*", mem)
local hw = ffi.cast("uint16_t*", mem)
local w = ffi.cast("uint32_t*", mem)
local function bi(a) return a - 0x80000000 end
local FROM = FROM or 20000
local DUMP_LO = DUMP_LO or 0x801B0000
local done = false
L.on_write(0x80095DD4, 0x80095DD5, L.safe(function(addr, width, ...)
  if done or L.frame < FROM then return end
  done = true
  local pc = L.pc()
  local r = PCSX.getRegisters()
  local parts = {}
  for _, k in ipairs({"pc", "hi", "lo", "v0", "v1", "a0", "a1", "a2", "a3", "gp", "ra", "sp",
                      "t0", "t1", "t2", "t3", "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7"}) do
    local ok, v = pcall(function() return r[k] end)
    if ok and v then parts[#parts + 1] = k .. "=" .. string.format("%08x", v) end
  end
  L.log(string.format("HIT f%d addr=%08x pc=%08x %s", L.frame, addr, pc, table.concat(parts, " ")))
  local win = {}
  for i = 15, 0, -1 do
    local a = pc - i * 4
    win[#win + 1] = string.format("%08x:%08x", a, w[math.floor(bi(a) / 4)])
  end
  L.log("WIN " .. table.concat(win, " "))
  local f = Support.File.open(OUT .. "module_dump.bin", "TRUNCATE")
  local d = ffi.string(ffi.cast("const char*", DUMP_LO), 0x4000)
  f:write(d); f:close()
  L.log("dumped 0x4000 at " .. string.format("%08x", DUMP_LO))
end))
