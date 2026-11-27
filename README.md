# AI Camera Man: Wi-Fi pan-tilt for the Anycubic Kobra 3 camera

A 3D-printed pan-tilt gimbal for the Kobra 3 camera, so the printer camera can look around: the whole bed, the nozzle, the first layer, or the room. Two 9g servos on an **ESP32-S2 mini** with a tiny web API, so a browser, a script, Home Assistant or an AI assistant can aim it.

By **Mad Black Labs** (AfroTech Industries). Video + build log: https://web.makergarage.app/project/p_7169d6028be5

**Don't have a printer, or want one printed and assembled?** Order prints and custom designs from PrintLabs: https://samuelwalkerat.wixsite.com/afrotech-industries

![parts](docs/parts_preview.png)

## What's here
| Folder | What |
|---|---|
| `stl/` | Print-ready parts: `gimbal_base` (holds the pan servo upright), `gimbal_yoke` (holds the tilt servo), `gimbal_tilt_bracket` (U bracket supported on both sides, 40 mm reach), plus an optional electronics box (`enclosure_*`) |
| `cad/` | Python (manifold3d) scripts that generate the parts. Change a number, re-run, get new STLs |
| `firmware/` | PlatformIO project for the LOLIN S2 Mini |
| `docs/schematic.svg` | Wiring |

## How it mounts
The base has an 11.66 mm ball on a stem, the same as the camera cover of
**"ADJUSTABLE KOBRA-3 CAMERA MOUNT V2" by Darren 3d print** (Makeronline model 127631), so the gimbal plugs into that
mount's ball socket on the rail. The camera then sits on the tilt bracket's T-slot in a ball adapter cut from that
mount's own socket. **That adapter is not included**: the original model is personal-use only. Download the mount from
its author, put its socket part in `cad/ref/k3_adjustable_ball_socket.stl`, and `build_gimbal.py` will make the
adapter for you.

## Bill of materials
- 2x SG90 / MG90S 9g servos (with the screws and straight horns from the bag)
- 1x LOLIN (Wemos) S2 Mini (ESP32-S2)
- 5 V supply, 1 A or more (USB is fine), jumper wires
- Printed parts: about 2 h, PLA or ABS

## Printing
0.2 mm layers, 3-4 walls, 20 % infill, **no supports**: every STL is already turned for printing.
To change sizes, edit the constants at the top of `cad/build_gimbal.py` (`REACH` = tilt axis to the camera bar,
servo sizes) and run `pip install manifold3d numpy pillow && python cad/build_gimbal.py`.

## Wiring
![schematic](docs/schematic.svg)
- Pan servo signal -> **GPIO 16**, tilt servo signal -> **GPIO 18**
- Servo + (red) -> **5 V supply**, servo - (brown) -> GND, and **join all grounds** with the S2 Mini
- Optional: GPIO 33 drives a light (transistor/MOSFET), GPIO 35 a Meccanoid servo chain (see `mecca.h`)

## Firmware
1. Install PlatformIO. Set a password for wireless updates, then build and upload over USB:
   ```
   set PLATFORMIO_BUILD_FLAGS=-DOTA_PASSWORD=yourpassword -DAP_PASSWORD_STR=\"your-setup-pass\"
   pio run -t upload
   ```
2. First boot: join the **CameraPanTilt** Wi-Fi (the setup password you chose), open http://192.168.4.1 and save your home Wi-Fi.
3. API (from any device on your network):
   - `/move?pan=90&tilt=90` - aim
   - `/preset?name=bed` / `/save?name=bed` - go to / store a named view (`bed`, `nozzle`, anything)
   - `/state` - current angles (JSON)
   - Wireless update: `POST /update` with header `X-Update-Password`
   USB serial works too: `move 90 90`, `preset bed`, `save bed`, `state`, `wifi-clear`.

The servos glide one at a time and are released after 800 ms so they don't buzz or heat up.

## Roadmap
- Taller base option for a higher, more top-down view
- Snapshots + AI print checking examples (bed clear, first layer, spaghetti)

## License
- Hardware (STL, CAD scripts, schematic): **CERN-OHL-P v2** (permissive)
- Firmware: **MIT**

Made in Brooklyn by Mad Black Labs. Remixes welcome: tag us.
