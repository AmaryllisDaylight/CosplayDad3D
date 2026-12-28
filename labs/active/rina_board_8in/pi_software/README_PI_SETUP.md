# Rina-chan Board 8" LCD — Raspberry Pi Zero 2 W Setup Guide

## 1. Flash SD Card
1. Use **Raspberry Pi Imager** to flash **Raspberry Pi OS Lite (32-bit or 64-bit)** onto a 32 GB microSD card.
2. In OS Customisation settings:
   - Hostname: `rina` (so the web remote is `http://rina.local:8080`)
   - Enable SSH and configure your phone's mobile hotspot SSID/password if you want convention phone control.

## 2. Force 1024×768 Landscape HDMI Output
Add to `/boot/firmware/config.txt`:
```ini
hdmi_force_hotplug=1
hdmi_group=2
hdmi_mode=16
disable_overscan=1
```
*(Note: If you mount the `HJ080IA-01E` upside-down, add `display_hdmi_rotate=2`.)*

## 3. Install & Generate Starter Faces
```bash
sudo apt update && sudo apt install -y python3-pygame python3-pil python3-rpi.gpio
mkdir -p ~/rina_board
# Copy pi_software/* into ~/rina_board/
cd ~/rina_board
python3 generate_faces.py
python3 rina_face_os.py
```

## 4. Right Earcup Button Wiring (4× Tactile Switches → Pi Zero 2 W)
All 4 switches share **one common `GND`** wire (5 thin 22 AWG silicone wires total through the hollow coaxial right pivot + `5V` & `GND` power = cleanly fits inside the `Ø7.2 mm` coaxial bore!):
- **Button 1 (Next Face):** `GPIO 17` (Pin 11) → `GND`
- **Button 2 (Prev Face):** `GPIO 27` (Pin 13) → `GND`
- **Button 3 (Instant Happy/Blush):** `GPIO 22` (Pin 15) → `GND`
- **Button 4 (Brightness Cycle):** `GPIO 23` (Pin 16) → `GND`

## 5. Auto-Start on Boot (systemd)
Create `/etc/systemd/system/rina-board.service`:
```ini
[Unit]
Description=Rina-chan Board Fullscreen OS
After=multi-user.target

[Service]
ExecStart=/usr/bin/python3 /home/pi/rina_board/rina_face_os.py
WorkingDirectory=/home/pi/rina_board
Restart=always
User=root

[Install]
WantedBy=multi-user.target
```
Enable with `sudo systemctl enable --now rina-board.service`.

## 6. Adding Custom Expressions
Just drop any `1024×768` `.png` or animated `.gif` (with `#FFFFFF` pure white background) into `~/rina_board/faces/` and reboot!
