"""Physical placement tradeoffs for the measured exceptions."""
REASONS = {
    'C_USBC1_IN_HF': 'C_USBC1_IN occupies the space between the controller supply pin and its high-frequency capacitor.',
    'C_SBCHDR_IN': 'The eFuse sits at the upstream receptacle. Its capacitor remains behind the input barrel field and current-limit resistor.',
    'C_BUCK5_B1_BOOT': 'The bootstrap capacitor is on the switch side of the winding, beyond the high-frequency input capacitor.',
    'R_BUCK5_B1_FB_TOP': 'The feedback divider sits outside the feed-forward and soft-start capacitors.',
    'R_BUCK5_B1_MODE_H': 'The regulator bypass capacitor occupies the direct path to the mode pin.',
    'R_BUCK5_B1_MODE_L': 'The mode divider sits outside the bulk input capacitor.',
    'C_PORT1_DVDT': 'The current-limit resistor and input barrel field sit between the eFuse and timing capacitor.',
    'C_PORT1_IN': 'The input capacitor sits beyond the barrel field that carries the port current.',
    'C_USBC_15W_VBUS_1': 'The timing capacitor and the port input field occupy the space south of the eFuse.',
    'R_BUCK5_B2_FB_TOP': 'The feedback pickup is beyond the input ceramics beside the port test pad.',
    'R_BUCK5_B2_MODE_L': 'The mode divider sits outside C_BUCK5_B2_IN3.',
    'C_USBC_15W_VBUS_2': 'The port controller and reference resistor occupy the direct path to the eFuse.',
    'Q_PORT1_EN': 'Both controller input capacitors occupy the approach to the eFuse enable pin.',
    'Q_PORT2_EN': 'The enable divider and bypass capacitors occupy the approach to the eFuse enable pin.',
    'R_USB_RESET_BIAS': 'The upstream port controller and its high-frequency capacitor lie between the resistor and reset transistor.',
}
