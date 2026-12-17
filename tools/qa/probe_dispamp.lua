-- probe_dispamp.lua: scratch A/B for the v21b dispatcher-store amplifier.
-- Hook site 0x8003D854 = the EXE dispatcher store sw $v0,0x1568($at) (stable
-- EXE text, present from boot): replace it with j cave; the cave replays the
-- store recomputing the clock from memory (the j's delay slot clobbers $v0),
-- adding K=2 while L2+R2 are held and the cutscene state word reads 2.
-- INJECT=1 writes; INJECT=0 logs only. Poking at f2 beats the first post-
-- restore execution of the dispatcher block, so dynarec compiles the hook in.
local SITE = 0x8003D854
local CAVE = tonumber(os.getenv("FFWD_CAVE") or "") or 0x8004B9A0
local NW = tonumber(os.getenv("FFWD_NW") or "") or 29
local ND = NW
local HOOK_WORD = 0x08012E68
local CAVE_CODE = "deadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef"
local STATE, CLK = 0x80095DD4, 0x80051568
local mem = PCSX.getMemPtr()
local function rd(a) return ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] end
local function rd8(a) return ffi.cast("uint8_t*", mem + (a - 0x80000000))[0] end
local function wr32(a, v) ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] = v end
local function wr8(a, v) ffi.cast("uint8_t*", mem + (a - 0x80000000))[0] = v end
INJECT = INJECT or tonumber(os.getenv("FFWD_INJECT") or "") or 0
local done = false
L.on_frame(function(f)
  if f == 2 or f == 2400 or f == 3000 then
    local offs = {}
    for i = 0, 166 do
      if rd8(CAVE + i * 4) ~= 0 then offs[#offs + 1] = string.format("+%d", i * 4) end
    end
    L.log(string.format("SPAN f%d dirty=%d offs=%s", f, #offs, table.concat(offs, ",")))
  end
  if f >= 2380 and f <= 2480 then
    L.log(string.format("FZ %d state=%04x clk=%08x site=%08x c0=%08x c1=%08x padw=%04x",
      f, rd(STATE) & 0xFFFF, rd(CLK), rd(SITE), rd(CAVE), rd(CAVE + 4), rd(0x80062D78)))
  end
  if f % 20 == 0 then
    L.log(string.format("f%d state=%04x clk=%08x site=%08x padw=%04x ent=%08x amp=%08x",
      f, rd(STATE) & 0xFFFF, rd(CLK), rd(SITE), rd(0x80062D78),
      rd(0x8004BBA0), rd(0x8004BBA4)))
  end
  if not done then
    if f > 300 then
      done = true
      L.log(string.format("INJ TIMEOUT: site=%08x", rd(SITE)))
      return
    end
    local site = rd(SITE)
    if site ~= 0xAC221568 then return end
    done = true
    local dirty = 0
    for i = 0, ND - 1 do if rd8(CAVE + i * 4) ~= 0 then dirty = dirty + 1 end end
    L.log(string.format("INJ f%d site=%08x dirty=%d/158 mode=%s", f, site, dirty,
      INJECT ~= 0 and "inject" or "log"))
    if INJECT ~= 0 and dirty == 0 then
      for i = 1, NW do
        for b = 0, 3 do
          local p = (i - 1) * 8 + b * 2 + 1
          wr8(CAVE + (i - 1) * 4 + b, tonumber(CAVE_CODE:sub(p, p + 1), 16))
        end
      end
      if tonumber(os.getenv("FFWD_SITE") or "1") ~= 0 then wr32(SITE, HOOK_WORD) end
    end
    local bad, sitebad = 0, 0
    if INJECT ~= 0 then
      for i = 1, NW do
        for b = 0, 3 do
          local p = (i - 1) * 8 + b * 2 + 1
          if rd8(CAVE + (i - 1) * 4 + b) ~= tonumber(CAVE_CODE:sub(p, p + 1), 16) then
            bad = bad + 1
          end
        end
      end
      if rd(SITE) ~= HOOK_WORD then sitebad = 1 end
    end
    L.log(string.format("INJ done site=%08x cavebad=%d/%d sitebad=%d",
      rd(SITE), bad, NW, sitebad))
    return
  end
end)
