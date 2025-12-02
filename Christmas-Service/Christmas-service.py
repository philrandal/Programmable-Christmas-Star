#!/usr/bin/env python3
"""
Christmas Star Light Controller

Controls a programmable Christmas star with 26 LEDs, cycling through
three different lighting patterns in an infinite loop.
"""

from star import Star
from time import sleep

# Initialize star with PWM (Pulse Width Modulation) for smooth brightness control
star = Star(pwm=True)

# Get reference to all 26 LEDs on the star for individual control
leds = star.leds

# Main loop - cycles through all patterns indefinitely
while True:
    
    # ===================
    # TWINKLE PATTERN
    # ===================
    # Each LED pulses (fades in/out) in sequence, creating a gentle sparkle effect
    # Duration: ~60 seconds (300 pulses at 0.2s each)
    twinkle_loop = 300
    while twinkle_loop > 0:
        for led in leds:
            led.pulse()          # Smooth fade in and out
            sleep(.2)            # Brief pause between pulses
            twinkle_loop -= 1

    # ===================
    # SLOW WALK PATTERN
    # ===================
    # LEDs light up one at a time around the star, starting slowly
    # and accelerating until it becomes a rapid spin effect
    step = 0.5   # Initial delay between LED changes (seconds)
    count = 0    # Tracks current position in the LED sequence
    
    while True:
        # Light each LED in sequence (skip position 0 to avoid double-lighting)
        if(count % 26 != 0):
            leds[count % 26].on()
            sleep(step)
            leds[count % 26].off()

        count += 1
        step = step * 0.99  # Decrease delay by 1% each step (exponential acceleration)

        # When speed reaches near-instant, end with a dramatic finale
        if(step <= 0.0001):
            star.inner.blink(on_time=0.5, off_time=0.5, n=5)  # Flash inner ring 5 times
            sleep(5)           # Pause before next pattern
            count = 0          # Reset position counter
            step = 2           # Reset step (note: not used after break)
            break

    # ===================
    # IN/OUT PATTERN
    # ===================
    # Alternates between inner and outer LED rings, creating a
    # pulsing/breathing effect between the star's two layers
    # Duration: ~60 seconds (120 toggles at 0.5s each)
    in_out_loop = 120
    star.inner.on()            # Start with inner ring illuminated
    while in_out_loop > 0:
        star.toggle()          # Switch between inner and outer rings
        sleep(.5)
        in_out_loop -= 1
