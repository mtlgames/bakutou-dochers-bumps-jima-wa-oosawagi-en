-- Recon warp: write main-state STATE to $7E0001 at frame AT (default 5), after the RAM writes in POKES
-- ({{addr, value16}, ...}); dump VRAM/CGRAM/OAM at DUMP_AT. State list: docs/re/engine.md.
--   emu.py ROM --state-in work/states/title.mss --script tools/debug/state.lua --var STATE=0x24
local mem = emu.memType.snesMemory
local function w16(a, v)
  emu.write(a, v & 0xFF, mem)
  emu.write(a + 1, v >> 8, mem)
end
local first
L.on_frame(function(f)
  first = first or f
  if f - first == (AT or 5) then
    for _, p in ipairs(POKES or {}) do w16(p[1], p[2]) end
    w16(0x7E0001, STATE)
    L.log(string.format("state %02X written", STATE))
  end
  if DUMP_AT and f - first == DUMP_AT then L.dump_ppu("ppu") end
end)
