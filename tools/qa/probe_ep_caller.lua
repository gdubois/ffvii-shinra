-- probe_ep_caller.lua: catch the episode-end writer's caller context live.
-- On the state=4 store at BATRES.X 0x801B0964 (frame >= FROM), log every resolvable register
-- (scalar names first, then r[0..31] if the struct exposes a GPR array), $ra at hit time (the
-- writer shares its caller's frame, so $ra is the caller's continuation), and a 0x90-byte stack
-- window at $sp. The stack window + $ra name the caller for an offline disassembly.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local FROM = FROM or 20000
local done = false

local function regnames(r)
  local out = {string.format("pc=%08x", r.pc)}
  for i = 0, 33 do
    out[#out + 1] = string.format("r%d=%08x", i, r.GPR.r[i])
  end
  return table.concat(out, " ")
end

L.on_write(0x80095DD4, 0x80095DD5, L.safe(function(addr, width, ...)
  if done or L.frame < FROM then return end
  local pc = L.pc()
  if pc ~= 0x801B0964 then return end
  done = true
  local r = PCSX.getRegisters()
  L.log(string.format("HIT f%d pc=%08x %s", L.frame, pc, regnames(r)))
  local sp = r.GPR.r[29]
  if sp and sp >= 0x80000000 and sp < 0x80200000 then
    local bi = sp - 0x80000000
    local win = {}
    for i = 0, 35 do
      win[#win + 1] = string.format("%08x:%08x", sp + i * 4, w[math.floor(bi / 4) + i])
    end
    L.log("STACK " .. table.concat(win, " "))
  end
  local ra = r.GPR.r[31]
  if ra and ra >= 0x80000000 and ra < 0x80200000 then
    local cb = ra - 0x80000000
    local win = {}
    for i = 4, -4, -1 do
      local a = ra + i * 4
      if a >= 0x80000000 then
        win[#win + 1] = string.format("%08x:%08x", a, w[math.floor((a - 0x80000000) / 4)])
      end
    end
    L.log(string.format("CALLER ra=%08x %s", ra, table.concat(win, " ")))
  end
end))