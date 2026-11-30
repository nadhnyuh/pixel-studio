"""Cinematic effects on indexed canvases (palette LUTs only, no alpha).

    lut.py     identity_lut compose palette_lut ramp_lut toward_lut ramps_of
               cycle_indices base_indices; RampMap + shift_ramp light_ramp
               dark_ramp fog_ramp
    light.py   light_pool cone god_rays rim_light vignette flicker
               halo_bands edge_rim quantise_rows
               (+ radial radial_irregular quantise apply_field for custom fields)
    atmos.py   fog_layer depth_fog reflection light_streak
    cycle.py   CycleSpec apply_cycles render_cycled add_cycle_slots cycle_slots
               cycle_lut paint_phase paint_path check_loop
    moods.py   mood palette recipes (studio/palettes/mood-*.json)

Numbers come from docs/research/cinematic-techniques.md (and
reference-study.md for the mood recipes). Deterministic: every random
choice takes a ``seed``.
"""
from .lut import (RampMap, as_ramp_map, base_indices, compose, cycle_indices, dark_ramp,
                  fog_ramp, identity_lut, light_ramp, palette_lut, ramp_lut, ramps_of,
                  shift_ramp, toward_lut)
from .light import (FALLOFF, apply_field, cone, edge_rim, flicker, god_rays, halo_bands,
                    light_pool, quantise, quantise_rows, radial, radial_irregular, rim_light, vignette)
from .atmos import depth_fog, fog_layer, light_streak, reflection
from .cycle import (CycleSpec, add_cycle_slots, apply_cycles, check_loop, cycle_lut,
                    cycle_slots, paint_path, paint_phase, render_cycled)

__all__ = [n for n in dir() if not n.startswith("_")]
