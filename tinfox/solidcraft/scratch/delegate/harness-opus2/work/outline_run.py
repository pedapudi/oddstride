"""Shared audit_outline (floor, roll clock, whole-robot and corner silhouettes) on the opus2 candidate; output here."""
import sys, pathlib; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import loop; loop.activate()
sys.path.insert(0,'build/chassis_d_upper_release')
import audit_outline as ao
ao.here=pathlib.Path('scratch/delegate/harness-opus2/work'); ao.static=loop.route.static; ao.flex=loop.route.flex; ao.world=loop.route.world
ao.check()
