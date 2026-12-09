-- probe_dmgdisplay.lua: runtime QA for the >9999 damage display path (status.md open item).
--
-- Goal: put a damage number >= 10000 on screen in the opening battle using runtime RAM writes
-- only (no image rebuild), and show the enemy HP delta equals the shown number.
--
-- Addresses derived from work/capqa RAM dumps + BATINI disassembly (full derivation:
-- work/qa_dmgdisplay/NOTES.md):
--   Cloud battle-status SOURCE @ 0x8009D84C (stats +4..+0xE = 36/24/23/17, HP +0x10/+0x12 =
--     265/302, cap +0x16 = 32000): read ONCE by BATINI at battle init -- boosting it
--     mid-battle does nothing (run2: damage stayed 21 with str=32767).
--   BATINI copies source -> $a2 intermediate @ 0x800F83E0 (found by scanning the qa8 dumps
--     for the BATINI store fingerprint): +0x0d/+0x0e = 36/23 (bytes), +0x20/+0x22 = 24/17
--     (halfwords), +0x2c/+0x30 = cur/max HP (265/302). The damage formula reads $a2 --
--     boosting it mid-battle scales every hit.
--   Enemy HP exists only in the display mirror 0x80151702 (116->115->104; no other RAM word
--     carries that sequence), so the enemy cannot survive a >=10000 hit: the run lands a
--     killing blow. The overlay is tied to the hit event, so the number still renders; the
--     mirror's pre-hit value bounds the delta cross-check.
--
-- Method: detect battle init by the cap halfword 0x800F5E76 == 32000 plus the $a2 fingerprint
-- (max HP 302 @ +0x30, bytes 36/23 @ +0x0d/+0x0e), then write 255/255 + 0x7FFF/0x7FFF into
-- $a2's stat fields (and 0x7FFF into the source halfwords as a clobber guard). Watch the enemy
-- mirror every frame; on any positive delta burst-capture 60 frames (overlay shows ~1 s).
local ffi = require("ffi")
local h = ffi.cast("uint16_t*", ffi.cast("uint8_t*", PCSX.getMemPtr()))
local function rd(a) return h[(a - 0x80000000) / 2] end
local function wr(a, v) h[(a - 0x80000000) / 2] = v end
local b = ffi.cast("uint8_t*", ffi.cast("uint8_t*", PCSX.getMemPtr()))
local function rd8(a) return b[a - 0x80000000] end
local function wr8(a, v) b[a - 0x80000000] = v end

local STR = { 0x8009D854, 0x8009D856, 0x8009D858, 0x8009D85A }
local EHP, EMPH = 0x80151702, 0x80151704
local BOOST, EHP_NEW = 0x7FFF, 60000

-- Watch mode (--var MODE=watch, needs --debugger): discovery for the real attacker-strength
-- address. The boost run proved the four candidates are NOT strength (damage stayed <=21 with
-- str=32767) and that 0x80151702 is a bouncing mirror (engine clobbers it 2 frames after
-- battle init: 60000->120). So: watchpoint every write of Cloud's HP (0x8009D85C) and of the
-- enemy mirror to get the pc of the damage-apply code, and watchpoint reads of the candidates
-- (2-byte, matching lhu) to confirm they are never read by the formula. The pc's disassembly
-- reveals the real strength field and the real HP address.
if MODE == "watch" then
  local function logregs(tag)
    local ok, e = pcall(function()
      local parts = {}
      for k, v in pairs(PCSX.getRegisters()) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
      table.sort(parts)
      L.log(tag .. " " .. table.concat(parts, " "))
    end)
    if not ok then L.log(tag .. " regs err: " .. tostring(e)) end
  end
  local ncloudw, nenemw = 0, 0
  L.on_write(0x8009D85C, 0x8009D85D, function()
    ncloudw = ncloudw + 1
    if ncloudw <= 12 then
      L.log(string.format("CLOUDHP-WRITE #%d pc=%08x new=%d", ncloudw, L.pc(), rd(0x8009D85C)))
      logregs("  regs")
    end
  end)
  L.on_write(0x80151702, 0x80151703, function()
    nenemw = nenemw + 1
    if nenemw <= 24 then
      L.log(string.format("EHP-WRITE #%d pc=%08x new=%d", nenemw, L.pc(), rd(0x80151702)))
      logregs("  regs")
    end
  end)
  for i, a in ipairs(STR) do
    local n = 0
    L.on_read(a, a + 1, function()
      n = n + 1
      if n <= 6 then L.log(string.format("STR%d-READ #%d pc=%08x val=%d", i, n, L.pc(), rd(a))) end
    end)
  end
  L.on_frame(L.safe(function(n)
    if n % 600 == 0 then
      L.log(string.format("F%d cloud=%d/%d ehp=%d/%d cw=%d ew=%d", n, rd(0x8009D85C), rd(0x8009D85E),
        rd(EHP), rd(EMPH), ncloudw, nenemw))
    end
  end))
  return
end

-- Cap watch mode (--var MODE=capwatch, needs --debugger): run5 proved the damage formula
-- reads NEITHER the source halfwords NOR $a2+0x0d/+0x0e/+0x20/+0x22 (damage stayed 21 with
-- all boosted). The engine clamps damage at the per-entity cap (0x800F5E76), so the damage
-- function must read it: a read watchpoint there pins its pc even on a 21-damage hit. Also
-- watches $a2+0x0c (both access widths -- the field is a byte, the formula may lhu it) and
-- the two stride-116 fields the aggregator at 0x800a9da0 reads, to map every reader.
if MODE == "capwatch" then
  local targets = {
    { 0x800F5E76, 0x800F5E77, "CAP2" },
    { 0x800F83EC, 0x800F83EC, "A2C1" },
    { 0x800F83EC, 0x800F83ED, "A2C2" },
    { 0x800F5E88, 0x800F5E89, "E88" },
    { 0x800F5E8A, 0x800F5E8B, "E8A" },
  }
  for _, t in ipairs(targets) do
    local n = 0
    L.on_read(t[1], t[2], function()
      n = n + 1
      if n <= 24 then L.log(string.format("%s-READ #%d pc=%08x val=%d", t[3], n, L.pc(), rd(t[1]))) end
    end)
  end
  L.on_frame(L.safe(function(n)
    if n % 600 == 0 then
      L.log(string.format("F%d cap=%d a2c=%d mirror=%d cloud=%d", n, rd(0x800F5E76),
        rd(0x800F83EC), rd(EHP), rd(0x8009D85C)))
    end
  end))
  return
end

-- RAM-diff mode (--var MODE="ramdiff"): the capwatch run proved the damage formula reads NONE
-- of the stat candidates mid-hit (cap 0x800F5E76 never read in battle; $a2+0x0c read only once
-- at init; 0x5e88/0x5e8a only at boot), so boosting stats cannot work. Instead find the damage
-- find the damage EVENT struct empirically: dump full 2MB RAM on the last stable pre-hit frame
-- and on the hit frame itself (1-frame diff, mirror 120->99), then diff offline to locate the
-- the shown damage. Also note BATINI runs at 0x801b19xx at runtime (run7 watchpoint pc), not
-- the 0x800Axxxx the static BATTLE.X mapping implied -- the full dump lets us disassemble the
-- real code at any runtime pc.
if MODE == "ramdiff" then
  local OUT = "/mnt/d/ai_workbench/translate/ffvii-shinra/work/qa_dmgdisplay/run11"
  local function writebin(path, s)
    local f = assert(io.open(path, "wb"))
    f:write(s)
    f:close()
    L.log("DUMP " .. path .. " bytes=" .. #s)
  end
  local initf, prev, prebuf, trig = nil, nil, nil, nil
  L.on_frame(L.safe(function(n)
    local m = rd(EHP)
    if not initf then
      if rd(0x800F5E76) == 32000 and rd(0x800F8410) == 302 then
        initf = n
        L.log("INIT F" .. n .. " mirror=" .. m)
      end
      return
    end
    if trig then return end
    if prebuf and prev and prev >= 110 and m <= prev - 15 then
      if prebuf then writebin(OUT .. "/pre.bin", prebuf) else L.log("WARN no prebuf") end
      writebin(OUT .. "/hit.bin", ffi.string(ffi.cast("uint8_t*", PCSX.getMemPtr()), 0x200000))
      L.log(string.format("HIT F%d mirror %d -> %d (delta %d)", n, prev, m, prev - m))
      trig = true
      return
    end
    if m >= 110 and (n - initf) >= 140 then
      prebuf = ffi.string(ffi.cast("uint8_t*", PCSX.getMemPtr()), 0x200000)
    end
    prev = m
  end))
  return
end

-- Mode "bosource": boost Cloud's SOURCE stats every frame starting well before battle
-- init (~F15000 vs BATINI ~F17885), so the battle-init copy propagates the boosted
-- strength down the damage chain (source -> $a2/entity -> formula). run2 boosted the
-- source AT init (after BATINI already read it) and saw no effect; this boosts BEFORE.
if MODE == "bosource" then
  local A2S = 0x800F83E0
  local prev_hp, hit_left, logged = nil, 0, false
  L.on_frame(L.safe(function(n)
    if n >= 15000 and n <= 19500 then
      for _, a in ipairs(STR) do wr(a, BOOST) end
    end
    if n >= 15000 and not logged then
      logged = true
      L.log(string.format("F%d SRC-BOOST rb=%d,%d,%d,%d a2hw=%d,%d a2b=%d,%d cap=%d",
        n, rd(STR[1]), rd(STR[2]), rd(STR[3]), rd(STR[4]),
        rd(A2S + 0x20), rd(A2S + 0x22), rd8(A2S + 0x0d), rd8(A2S + 0x0e), rd(0x800F5E76)))
    end
    local ehp = rd(EHP)
    if prev_hp and prev_hp > 0 and prev_hp - ehp >= 5 then
      L.log(string.format("F%d HIT mirror %d -> %d (delta %d)", n, prev_hp, ehp, prev_hp - ehp))
      if hit_left == 0 then hit_left = 60 end
    end
    if hit_left > 0 then
      L.shot(string.format("hit%02d.png", 60 - hit_left))
      hit_left = hit_left - 1
    end
    if n % 300 == 0 then
      L.log(string.format("F%d src=%d,%d,%d,%d a2hw=%d,%d cap=%d mirror=%d/%d cloud=%d/%d",
        n, rd(STR[1]), rd(STR[2]), rd(STR[3]), rd(STR[4]),
        rd(A2S + 0x20), rd(A2S + 0x22), rd(0x800F5E76), rd(EHP), rd(EHP + 2),
        rd(0x8009D85C), rd(0x8009D85E)))
    end
    prev_hp = ehp
  end))
  return
end
local A2 = 0x800F83E0 -- Cloud's battle-status intermediate struct ($a2): the formula reads this
local MIRROR = 0x80151702 -- enemy HP mirror: 116->115->104 over the battle (real HP source unknown)
local written, prev_hp, hit_left = false, nil, 0
L.on_frame(L.safe(function(n)
  if not written then
    -- battle-init fingerprint: BATINI wrote the cap (32000 shipped) and $a2 (302/36/23)
    if rd(0x800F5E76) == 32000 and rd(A2 + 0x30) == 302
       and rd8(A2 + 0x0d) == 36 and rd8(A2 + 0x0e) == 23 then
      wr8(A2 + 0x0d, 255); wr8(A2 + 0x0e, 255)
      wr(A2 + 0x20, BOOST); wr(A2 + 0x22, BOOST)
      for _, a in ipairs(STR) do wr(a, BOOST) end -- clobber guard: source -> $a2 re-copies
      written = true
      L.log(string.format("F%d BATTLE-INIT boost a2: readback bytes=%d,%d hw=%d,%d maxhp=%d src=%d",
        n, rd8(A2+0x0d), rd8(A2+0x0e), rd(A2+0x20), rd(A2+0x22), rd(A2+0x30), rd(STR[1])))
    end
    return
  end
  local ehp = rd(MIRROR)
  if prev_hp and prev_hp > 0 and prev_hp ~= ehp then
    L.log(string.format("F%d HIT mirror %d -> %d (delta %d)", n, prev_hp, ehp, prev_hp - ehp))
    if hit_left == 0 then hit_left = 60 end
  end
  if hit_left > 0 then
    L.shot(string.format("hit%02d.png", 60 - hit_left))
    hit_left = hit_left - 1
  end
  if n % 300 == 0 then
    L.log(string.format("F%d a2 str=%d,%d hw=%d,%d maxhp=%d mirror=%d/%d cloud=%d/%d",
      n, rd8(A2+0x0d), rd8(A2+0x0e), rd(A2+0x20), rd(A2+0x22), rd(A2+0x30),
      rd(MIRROR), rd(MIRROR+2), rd(0x8009D85C), rd(0x8009D85E)))
  end
  prev_hp = ehp
end))