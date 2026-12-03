# esp32s3-usb-hid-bridge

![Text in, keystrokes out: a console sends lines such as "type Hello" and "moveto 16384 16384" over a virtual COM port to a LOLIN S3 Mini board, which the host computer sees as a real USB keyboard and mouse](docs/images/header.png)

Firmware that turns a **LOLIN S3 Mini (ESP32-S3)** into a USB **keyboard + mouse** driven by plain-text commands.
Plug the board in with one cable and the computer sees a composite USB device: a keyboard, a mouse and a virtual COM
port. You send a line such as `type hello`, `combo ctrl+c` or `moveto 16384 16384` to the port, and the board performs
it as genuine input — no drivers on the host. It is for people who want to drive a computer's keyboard and mouse from
a script: accessibility and switch access, KVM control, hardware-in-the-loop test automation, macro pads and stream
decks, presentation remotes.

**C++ · Arduino-ESP32 core · TinyUSB · PlatformIO · Python 3 + pyserial (host console) · MIT · no tagged release yet**

> A personal learning project for getting started with the ESP32-S3 and USB HID. Use it only on machines you own or
> are authorized to control.

## Quick start

You need a LOLIN S3 Mini (another ESP32-S3 board needs its own `board =` in `platformio.ini`), a USB **data** cable,
and Python 3.

```powershell
git clone https://github.com/BRANDAY/esp32s3-usb-hid-bridge.git
cd esp32s3-usb-hid-bridge
pip install platformio pyserial
```

1. **Enter download mode:** unplug the board, hold **BOOT**, plug it back in, release BOOT.
2. **Build and flash:** `python -m platformio run -t upload`
3. **Power-cycle** the board (unplug and replug, or press RST) so it starts the firmware.
4. **Send a first command.** Run the host console — it finds the board's COM port itself:

   ```powershell
   python scripts/serial_chat.py
   ```

   Type `ping` and Enter: the board answers `pong`. `move 100 0` moves the cursor 100 steps to the right.
   `type hello` types into the window that has focus — here the console itself, so `hello` lands on its input line
   (erase it before the next command). The full list: [command reference](docs/commands.md).

Why steps 1 and 3 are manual: once the board runs as a keyboard (USB-OTG mode), its programming port and esptool's
auto-reset are gone, so you enter download mode by hand and power-cycle afterwards. Details are in the
[ESP32 guide](docs/esp32-guide.md#flashing-a-usb-hid-firmware--the-one-catch).

## How it works

The board's ESP32-S3 has **native USB**, which is what makes a real USB keyboard possible (the classic ESP32 and the C3
can only do keyboard and mouse over Bluetooth LE). The firmware brings up a composite USB device and reads command
lines from its COM port; each line becomes HID reports to the host.

The diagrams below follow the [C4 model](https://c4model.com/): each level zooms into the one before it. Level 4,
the code itself, is [`src/main.cpp`](src/main.cpp) and [`scripts/serial_chat.py`](scripts/serial_chat.py).

### Level 1 · System context

Who drives the bridge and what it drives.

![C4 level 1: an operator types commands, or their automation script writes command lines over USB CDC serial, to the USB HID bridge; the bridge sends key presses and mouse input over USB HID to the host computer, where the operator watches the result; PlatformIO and esptool flash the firmware at build time](docs/images/c4-context.png)

### Level 2 · Containers

What runs where.

![C4 level 2: inside the USB HID bridge, the host console (Python, pyserial) sends command lines over USB CDC to the firmware on the board (C++, Arduino-ESP32, TinyUSB), which an automation script can also talk to directly; the firmware sends input over USB HID to the host computer, which enumerates one composite device](docs/images/c4-containers.png)

| Container | Technology | What it does |
|---|---|---|
| **Host console** | Python 3, pyserial — [`scripts/serial_chat.py`](scripts/serial_chat.py) | Finds the board's COM port by the Espressif USB vendor ID `0x303A`, sends each typed line, prints the board's replies |
| **Firmware** | C++, Arduino-ESP32 core, TinyUSB, PlatformIO env `s3hid` — [`src/main.cpp`](src/main.cpp) | Reads command lines from the CDC port, checks the `arm` interlock, drives the HID keyboard, relative mouse and absolute mouse; runs timed holds without blocking, releases stuck keys after 5 s idle, blinks the RGB LED (GPIO47) green on `OK`, red on `ERR` |

Your own program can replace the console: anything that writes text lines to the COM port at 115 200 baud works.

Two settings make HID work on the ESP32-S3, both easy to miss:

1. **`ARDUINO_USB_MODE=0`** in `platformio.ini` selects USB-OTG (TinyUSB). In the default hardware-CDC mode (`=1`)
   HID is unavailable.
2. **An explicit `USBCDC USBSerial;`** in the firmware. The automatic `CDC_ON_BOOT` path did not create the serial
   interface together with HID; constructing the object registers the CDC interface, so the COM port appears next to
   the keyboard and mouse. The absolute mouse is a custom HID device on the same interface under its own report ID
   (keyboard 1, mouse 2, absolute mouse 10).

## Documentation

| Document | What is in it |
|---|---|
| [Command reference](docs/commands.md) | Every command, the `OK:` / `ERR:` replies, the deadman and `arm` safety, an example session |
| [ESP32 from scratch](docs/esp32-guide.md) | A starter guide: the chip, the LOLIN S3 Mini, how firmware gets onto the board, flashing a HID firmware, troubleshooting |
| [`platformio.ini`](platformio.ini) | The build configuration with comments: board, USB mode flags, common commands |

## Limitations

- **No authentication:** any program that can open the COM port can type and click on the host.
- **`type` is US layout, ASCII only:** under another keyboard layout the host turns the key codes into other
  characters.
- **`moveto` and `park` address the primary monitor only.**
- **Flashing is manual:** download mode by hand before each upload, a power-cycle after it.
- **Fixed limits:** the firmware tracks up to 8 held keys, 12 timed releases pending at once, holds up to 10 minutes, lines up to 240
  characters.
- **Tested on the LOLIN S3 Mini only.** A learning project, no tagged release.

## License

Released under the [MIT License](LICENSE).
