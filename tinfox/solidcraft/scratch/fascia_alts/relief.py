from math import sqrt
from build_variants import cmd


def relief_commands():
    """A rear-open scallop with a pitch-axis radial boundary and a rounded lip."""
    axis_x = 221.9
    # 58 mm cable zone plus the original R4 lip. The cutter tip rolls off
    # axially and above the zone. All its cuts open to the rear (-X).
    edge_round, reach = 4.0, 62.0
    inner_y, top_z, bottom_z = 84.4, 4.5, -41.0
    upper_round = 6.0
    center_z = top_z - upper_round
    tangent_radius = reach - upper_round
    center_x = axis_x + sqrt(tangent_radius**2 - center_z**2)
    join_x = axis_x + (center_x-axis_x)*reach/tangent_radius
    join_z = center_z*reach/tangent_radius
    lower_x = axis_x + sqrt(reach**2 - bottom_z**2)
    back_x = 245.0

    def plane(x, z):
        return [x, -z]  # SolidCraft's XZ sketch basis points down in Z.

    a = plane(back_x, top_z)
    b = plane(center_x, top_z)
    c = plane(join_x, join_z)
    d = plane(lower_x, bottom_z)
    e = plane(back_x, bottom_z)
    result = []
    for side, suffix in ((1, 'Left'), (-1, 'Right')):
        sketch, tool = f'ReliefProfile{suffix}', f'ReliefTool{suffix}'
        y = side * inner_y
        result += [
            cmd('sketch.create', plane='XZ', offset=y, name=sketch),
            cmd('sketch.line', points=[a, b]),
            cmd('sketch.arc.center_point', start=b, end=c, center=plane(center_x, center_z)),
            cmd('sketch.arc.center_point', start=c, end=d, center=plane(axis_x, 0)),
            cmd('sketch.line', points=[d, e, a]),
            cmd('sketch.finish'),
            cmd('solid.extrude', distance=30, direction='positive' if side > 0 else 'negative',
                operation='new', body_name=tool, name=f'RearOpenCutter{suffix}'),
            cmd('solid.fillet', body=tool, faces=[[260, y, -10]], radius=edge_round,
                name=f'RoundReliefLip{suffix}'),
            cmd('solid.combine', operation='cut', target='SensorFascia', tools=[tool],
                name=f'CableScallop{suffix}'),
        ]
    result.append(cmd('browser.visibility', visible=False,
                      items=['ReliefProfileLeft', 'ReliefProfileRight']))
    return result
