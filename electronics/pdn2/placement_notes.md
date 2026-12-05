# Computer power placement

- The board outline is 146 × 76 mm. The left-edge link and the right-edge 12 V and USB-C plugs preserve the installed mating directions. Keep all six M3 mounting holes and the plug access in `service.csv`.
- The five J_LINK ground contacts enter the same return planes and lead to one connection at the motor core. Keep continuous reference planes on In1.Cu and In4.Cu and keep the buck's pulsed return local to its input ceramics and low-side shunt.
- Keep the two output MOSFETs beside the total-current shunt and preserve their filled thermal vias, the clamp window and the direct shunt sense routes. The battery UVLO divider starts on the back of the board outside the plate contact. The USB-C shutdown command crosses on In1.Cu.
- Use the existing VBAT_AUX clearances. The outer-layer battery-net spacing is 0.60 mm. Route battery input and raw and protected 12 V paths in wide copper with parallel vias where current changes layers.
- Place the input ceramics alongside the half bridge. Keep the bootstrap and gate traces short, and Kelvin-connect the current-sense shunts at their lands. Route the compensation and feedback components away from the switching node.
- Locate the overvoltage controller next to its series MOSFET and shunt. Keep the raw and protected copper distinct. Put high-voltage bulk capacitance on the raw rail. The existing 35 V capacitors belong on the protected rail.
- Keep the USB-C regulator input and output high-frequency capacitors within 3 mm of the relevant pins. L2 covers the additional bulk capacitors. Keep the USB4105 pad trims from L4.
- Keep the fan controller bypass close to pin 21. Fan and USB-C branch e-fuses need short, two-ended land connections and room to spread heat into the board.
- L1 calls for IPC-4761 Type VII filled and capped vias wherever a drill intersects an SMD land. Regenerate the via-in-pad schedule from the released copper.
- Keep exposed backside lands and thermal barrels under the buck, output switches, current shunts and both USB-C power stages. A buck spreader and two raised 6061 faces compress insulating pads against these lands using the four non-plated M2 clamp holes. Keep the brake comparator and its divider parts clear of the exposed thermal contacts. Keep the NTC next to the high-side drain and route the total-current pickups directly to the inside edges of the shunt lands.
