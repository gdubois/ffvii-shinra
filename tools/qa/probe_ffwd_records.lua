-- probe_ffwd_records.lua: observation run for the ffwd skip hook revival (open item #2).
-- Same recipe as qa_limitrun3 (d3_junon.state + save57 card; gauge pokes gate the LIMIT
-- row; mode 2 Wait; five circles spaced 150 frames, the 4th confirms ~f3574), plus a
-- targeted word diff of the per-entity animation records. Static RE put the true
-- animation state at 0x800F1E54, stride 152 bytes/entity (render 0x800D9xxx reads
-- per-record fields 0/2/4/6/8/0xc/0xe into the per-frame scratch struct 0x800F57D8;
-- display driver 0x80044AC0 is a stateless transform). Every DIFF_EVERY frames each
-- 32-bit word of [RECLO, RECLO+NENT*152) is compared against the previous sample:
-- baseline logs "B addr val", every change logs "D frame addr old new". Offline
-- (group by entity=(addr-RECLO)/152, field=(addr-RECLO)%152; split words into the
-- two halfwords, byte-swapped for the LE host): the field that advances
-- monotonically or periodically through the cinematic is the frame counter a
-- chord-gated hook must multi-step. qa_ffwd_u pumped the battle accumulator
-- (0x800F39E4) and desynced the battle - this region is decoupled from it.
-- Vars: CONFIRM, DIFFLO, DIFFHI, DIFF_EVERY, SHOTLO, SHOTHI.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE, ACTOR = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x800F39E0
local CONFIRM = tonumber(CONFIRM or 4000)
local DIFFLO = tonumber(DIFFLO or 3300)
local DIFFHI = tonumber(DIFFHI or 6700)
local DIFF_EVERY = tonumber(DIFF_EVERY or 5)
local RECLO, NENT, RECSTRIDE = 0x800F1E54, 20, 152
local RECHI = RECLO + NENT * RECSTRIDE            -- 0x800F2A3C
local LO_W = 247701                               -- off(RECLO) / 4
local N = NENT * RECSTRIDE / 4                    -- 760 words
local SHOTLO = tonumber(SHOTLO or 3400)
local SHOTHI = tonumber(SHOTHI or 6400)

local prev = ffi.new("uint32_t[?]", N)
local initialized, changes = false, 0

L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  if n % 30 == 0 and n >= 300 then
    L.log(string.format("S %d menu=%04x pause=%04x mode=%04x actor=%08x g=%02x/%02x/%02x",
      n, r16(MENU), r16(PAUSE), r16(MODE), r32(ACTOR),
      r8(GAUGE[1]), r8(GAUGE[2]), r8(GAUGE[3])))
  end
  if n >= DIFFLO and n <= DIFFHI then
    if not initialized then
      for i = 0, N - 1 do
        prev[i] = mem32[LO_W + i]
        L.log(string.format("B %08x %08x", RECLO + i * 4, prev[i]))
      end
      initialized = true
      L.log(string.format("DIFFSTART %d %08x-%08x every=%d words=%d",
        n, RECLO, RECHI, DIFF_EVERY, N))
    elseif (n - DIFFLO) % DIFF_EVERY == 0 then
      for i = 0, N - 1 do
        local v = mem32[LO_W + i]
        if v ~= prev[i] then
          L.log(string.format("D %d %08x %08x %08x", n, RECLO + i * 4, prev[i], v))
          prev[i] = v
          changes = changes + 1
        end
      end
    end
  end
  if n == CONFIRM + 400 then
    local consumed = false
    for i = 0, 2 do
      if r8(GAUGE[i + 1]) == 0x00 then consumed = true end
    end
    L.log(string.format("CONSUMED %s at %d", tostring(consumed), n))
  end
  if SHOTLO > 0 and n >= SHOTLO and n <= SHOTHI and (n - SHOTLO) % 150 == 0 then
    L.shot(string.format("anim_f%d.png", n))
  end
  if n == DIFFHI then
    L.log(string.format("END changes=%d", changes))
    L.finish(0)
  end
end))