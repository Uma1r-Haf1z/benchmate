# Benchmate

A lab partner for electronics beginners. Point at a part and ask what it is, or work out the right resistor without a camera at all.

Benchmate watches your bench through a webcam, works out which part you are pointing at, and answers from the lab manual with the page it used. It can also walk you through building a circuit one step at a time.

## What it does

- **Calculator:** the resistor for an LED, the pair that lowers a voltage, or how long a capacitor takes to charge. It gives values you can buy and a safe power rating. No camera, model or internet needed.
- **Point and ask:** by voice or typing, with the manual page beside the answer.
- **Guided builds:** step-by-step circuits, with the camera checking that each part is on the board.
- **What can I make:** list the parts you have and get circuits that use them.
- **Works offline:** answers come from Groq if you add a key, then a local Ollama model, then quotes from the manual.

## Start it on Windows

You need Python 3.10, 3.11 or 3.12.

1. Double-click `setup_windows.bat` once. It needs internet and takes about 10 minutes.
2. Run `run_benchmate.bat web` for the browser version, or `run_benchmate.bat` for the desktop window.

On macOS or Linux, run `./setup.sh`, then `source .venv/bin/activate && streamlit run app.py`.

[RUN_GUIDE.md](docs/RUN_GUIDE.md) covers controls and troubleshooting. [MANUAL_STEPS.md](docs/MANUAL_STEPS.md) covers keys, camera setup and training on your own parts.

## Calculator from the command line

```text
> python -m benchmate.cli calc led 9 2 20
Use 390 Ω, 0.5 W. The LED gets 17.9 mA (exact value 350 Ω).

> python -m benchmate.cli calc divider 5 3.3
> python -m benchmate.cli calc rc 10000 100
```

The numbers are supply volts, LED volts and milliamps; input and output volts; and ohms and microfarads.

## Limits

- The camera checks that parts are present and roughly placed. It cannot check your wiring, so check it yourself before switching on.
- LED voltages in the calculator are typical values. Your part's datasheet is the one to trust.
- Recognition depends on lighting, angle and your parts. Training on photos of your own kit helps most.

## Component detectors

The setup script downloads two detectors made by [Hassan Mroueh](https://github.com/hassanmroueh2003/Electronic-Component-Detection-using-YOLOv8) and [Ravi Ranjan](https://github.com/ravi-ranjan707089/ComponentDetector). They are not included here because neither project states a license. Ask them before any commercial use, or train your own with `scripts/train_yolo.py`.

## Tests

```sh
pip install -r requirements-dev.txt
python scripts/build_manual.py
python -m pytest
```

## Credits

Benchmate is based on [LabLens](https://github.com/ZephyrusZorro/lablens) by Faris Ruknuddin and ZephyrusZorro, used with permission. The camera, voice, manual search and guided builds are their work. The calculator is new.

The original has no open-source license, so please ask its authors before reusing this code.
