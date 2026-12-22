-- Log every sprite object a scene draws, once each: metasprite index, tile/attribute base, screen x, y (first seen),
-- then dump the PPU as sprites.*.bin. Run by tools/re/sprites.py from the scene savestates.
-- Hook: $82:8A36 in the display-list reader (docs/re/engine.md, Sprites): X = index * 2, Y = tile/attribute base.
local mem, seen, DUMP = emu.memType.snesMemory, {}, 4
local function s16(a)
  local v = emu.read(a, mem) | emu.read(a + 1, mem) << 8
  return v >= 0x8000 and v - 0x10000 or v
end
L.on_exec(0x828A36, 0x828A36, function()
  local s = emu.getState()
  local key = string.format("%04X %04X", s["cpu.x"] // 2, s["cpu.y"])
  if not seen[key] then
    seen[key] = true
    local d = 0x7E0000 + s["cpu.d"]
    L.log(string.format("SPRITE %s %d %d", key, s16(d + 0xA8), s16(d + 0xAA)))
  end
end)
local n = 0
L.on_frame(function()
  n = n + 1
  if n == DUMP then L.dump_ppu("sprites") end
end)
