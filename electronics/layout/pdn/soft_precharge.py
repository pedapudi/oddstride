"""Route the pulse shunt and protect the current controller’s OUT pin."""
from finish_pdn import Copper, pcb, xy


def point(position):
    return tuple(round(value, 4) for value in xy(position))


def remove_from(board, net, layer, nodes):
    """Remove local traces ending at an abandoned pad or branch point."""
    for item in list(board.GetTracks()):
        ends = {point(item.GetStart()), point(item.GetEnd())}
        if item.GetNetname() == net and item.GetLayer() == layer and ends.intersection(nodes):
            board.RemoveNative(item)


def strip_trial_escapes(board):
    top = pcb.F_Cu
    remove_from(board, 'VBAT_PROT', top, {(89.65, 31.5375), (89.9, 32.62), (92.35, 32.6)})
    remove_from(board, 'PCH_DRAIN', top, {(89.65, 37.4625), (92.825, 37.5), (88.8875, 36.7)})
    remove_from(board, 'PCH_SENSE', top, {(94.475, 37.5)})
    remove_from(board, 'PWR_GND', top, {(94.25, 32.6)})


def route_fitted_precharge(board, contract):
    strip_trial_escapes(board)
    move_timer_ground(board)
    remove_from(board, 'VBUS_MOTOR', pcb.F_Cu, {(87.8, 41.8), (89.15, 41.8)})
    remove_from(board, 'VBUS_MOTOR', pcb.In1_Cu, {(89.15, 41.8)})
    for track in board.GetTracks():
        if (track.GetNetname() == 'VBUS_MOTOR' and track.GetLayer() == pcb.In1_Cu
                and point(track.GetStart()) == (89.15, 38.6)):
            track.SetStart(pcb.VECTOR2I(pcb.FromMM(88.45), pcb.FromMM(37.9)))
    c = Copper(contract, board)
    route_precharge(c)
    route_out_clamp(c)


def route_precharge(c):
    at = c.at
    sense_in = (95.3, 37.5)
    feed_via = (90.25, 33.05)
    c.track('VBAT_PROT', 0, [at('C_PCH_IN', 1), (90.85, 32.45), feed_via])
    c.stub('C_PCH_IN', 2, (93.3, 31.35))
    c.track('PCH_DRAIN', 0, [at('R_PCH_SENSE', 1), (85.55, 35.89), (85.55, 36.7)])
    c.track('PCH_SENSE', 0, [at('R_PCH_SENSE', 2), sense_in])
    c.track('PCH_SENSE', 0, [at('R_PCH_SENSE_TOP', 2), (93.55, 39.25), sense_in])
    c.track('VBAT_PROT', 0, [at('R_PCH_SENSE_TOP', 1), (90.0, 38.575),
                            (90.0, 33.30), feed_via])


def move_timer_ground(board):
    """Keep the tracking capacitor's ground drop off the new sense pad."""
    for track in board.GetTracks():
        if (track.GetNetname() != 'PWR_GND' or track.GetLayer() != pcb.F_Cu
                or point(track.GetEnd()) != (92.2, 40.05)):
            continue
        position = pcb.VECTOR2I(pcb.FromMM(92.2), pcb.FromMM(40.5))
        if isinstance(track, pcb.PCB_VIA):
            track.SetPosition(position)
        else:
            track.SetEnd(position)


def route_out_clamp(c):
    at = c.at
    supply = (88.45, 37.9)
    sense = (88.0, 40.45)
    diode = (98.95, 42.4)
    c.stub('R_PCH_OUT', 1, supply)
    c.stub('R_PCH_OUT', 2, sense)
    c.track('PCH_OUT', 0, [at('R_PCH_OUT', 2), (89.0, 40.675), (89.0, 41.8),
                          at('U_PCH_LIMIT', 7)])
    c.stub('D_PCH_OUT', 1, diode)
    c.stub('D_PCH_OUT', 2, (101.8, 43.2))
    c.track('PCH_OUT', 2, [sense, (90.8, 40.45), (91.7, 39.55), (96.1, 39.55), diode])
