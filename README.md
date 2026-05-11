# Power Harmonics Analyzer

## Description
Real-time power harmonics analysis system using ESP32 and Python.
ESP32 collects voltage and current samples via ADC and sends them
to a Python server over WiFi using HTTP POST requests.

## Components
- ESP32
- Python (numpy, tkinter, matplotlib)

## How it works
- ESP32 reads voltage & current from ADC pins
- Sends data to Python HTTP server on port 8080
- Python performs FFT analysis and displays harmonics

## Harmonics Interpretation
- High Harmonic Content → core saturation or non-linear load
- Odd Harmonic Dominance → magnetic core properties
- Even Harmonics → unbalanced or asymmetrical operation
- Asymmetry in Waveforms → core saturation or unbalanced loads

## WiFi Setup
Update ssid and password in esp32_client.ino before uploading