idf_component_register(SRCS "testbed.c"
                       PRIV_REQUIRES esp_driver_gpio esp_driver_i2c esp_driver_twai esp_adc
                                     esp_driver_usb_serial_jtag vfs esp_timer)
