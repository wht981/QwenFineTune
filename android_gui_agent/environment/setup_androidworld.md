# AndroidWorld Setup (Official-Source Commands)

## Native Setup
```bash
git clone https://github.com/google-research/android_world.git
cd android_world
pip install -r requirements.txt
python setup.py install
```

## Emulator Launch
```bash
EMULATOR_NAME=AndroidWorldAvd
emulator -avd $EMULATOR_NAME -no-snapshot -grpc 8554
```

## Health Check
```bash
python minimal_task_runner.py --task=ContactsAddContact
```

## Important Notes
- Do not add `android-world` as a pip package in `requirements.txt`.
- Install AndroidWorld from source (git clone + setup).
- Windows users should prefer WSL2 for Python runtime.
